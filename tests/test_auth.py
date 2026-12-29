import pytest
from app.models import db, User

def test_user_password_hashing(app):
    with app.app_context():
        u = User(username="hash_test", email="hash@example.com", full_name="Hash User")
        u.set_password("mySecurePassword")
        assert u.password_hash != "mySecurePassword"
        assert u.check_password("mySecurePassword") is True
        assert u.check_password("wrongPassword") is False

def test_registration_and_login_flow(client, app):
    # Register new user
    res = client.post("/register", data={
        "full_name": "Radha Devi",
        "username": "radha_test",
        "email": "radha@example.com",
        "password": "password123",
        "confirm_password": "password123",
        "role": "mother_guardian",
        "village": "Rural Village 1",
        "district": "Hyderabad"
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Registration successful" in res.data or b"Radha Devi" in res.data

    # Log out (POST required to prevent logout CSRF)
    client.post("/logout", follow_redirects=True)

    # Login
    login_res = client.post("/login", data={
        "identifier": "radha_test",
        "password": "password123"
    }, follow_redirects=True)
    assert login_res.status_code == 200
    assert b"Welcome back" in login_res.data or b"Radha Devi" in login_res.data


def test_registration_privilege_escalation_blocked(client, app):
    """Public registration must never allow creating admin or health_worker accounts."""
    client.post("/logout")
    for attempted_role in ("admin", "health_worker"):
        uname = f"esc_{attempted_role}"
        res = client.post("/register", data={
            "full_name": "Attempt User",
            "username": uname,
            "email": f"{uname}@example.com",
            "password": "password123",
            "confirm_password": "password123",
            "role": attempted_role
        }, follow_redirects=True)
        assert res.status_code == 200
        with app.app_context():
            u = User.query.filter_by(username=uname).first()
            assert u is not None
            assert u.role == "mother_guardian"
        client.post("/logout")


def test_invalid_login_and_duplicates_and_email_validation(client, app):
    client.post("/logout")
    # Invalid login
    res = client.post("/login", data={"identifier": "nobody", "password": "wrong"})
    assert res.status_code == 200
    assert b"Invalid username/email or password" in res.data

    # Invalid email format
    res = client.post("/register", data={
        "full_name": "Bad Email",
        "username": "bademail1",
        "email": "not-an-email",
        "password": "password123",
        "confirm_password": "password123"
    })
    assert b"valid email address" in res.data

    # Password mismatch
    res = client.post("/register", data={
        "full_name": "Mismatch User",
        "username": "mismatch1",
        "email": "mismatch1@example.com",
        "password": "password123",
        "confirm_password": "password456"
    })
    assert b"Passwords do not match" in res.data

    # Short password
    res = client.post("/register", data={
        "full_name": "Short Pass",
        "username": "shortpass1",
        "email": "shortpass1@example.com",
        "password": "123",
        "confirm_password": "123"
    })
    assert b"at least 6 characters" in res.data

    # Valid registration then duplicate username/email
    client.post("/register", data={
        "full_name": "Dup User",
        "username": "dupuser1",
        "email": "dupuser1@example.com",
        "password": "password123",
        "confirm_password": "password123"
    })
    client.post("/logout")

    res_dup_user = client.post("/register", data={
        "full_name": "Dup User 2",
        "username": "dupuser1",
        "email": "dupuser2@example.com",
        "password": "password123",
        "confirm_password": "password123"
    })
    assert b"Username already exists" in res_dup_user.data

    res_dup_email = client.post("/register", data={
        "full_name": "Dup Email 2",
        "username": "dupuser3",
        "email": "DUPUSER1@EXAMPLE.COM",
        "password": "password123",
        "confirm_password": "password123"
    })
    assert b"email address already exists" in res_dup_email.data


def test_open_redirect_prevented(client, app):
    client.post("/logout")
    with app.app_context():
        if not User.query.filter_by(username="redir_user").first():
            u = User(username="redir_user", email="redir@example.com", full_name="Redir", role="mother_guardian")
            u.set_password("password123")
            db.session.add(u)
            db.session.commit()

    for bad_next in ("https://evil.example/phish", "//evil.example/phish", "javascript:alert(1)"):
        res = client.post(f"/login?next={bad_next}", data={
            "identifier": "redir_user",
            "password": "password123"
        }, follow_redirects=False)
        assert res.status_code == 302
        assert res.headers["Location"] == "/"
        client.post("/logout")

    # Local safe relative redirect still works
    res = client.post("/login?next=/facilities/", data={
        "identifier": "redir_user",
        "password": "password123"
    }, follow_redirects=False)
    assert res.status_code == 302
    assert res.headers["Location"] == "/facilities/"
    client.post("/logout")


def test_logout_rejects_get_and_unauthorized_redirects(client):
    res = client.get("/logout")
    assert res.status_code == 405

    for protected in ("/maternal/", "/child/", "/vaccination/", "/dashboard/", "/profile", "/admin/"):
        r = client.get(protected, follow_redirects=False)
        assert r.status_code == 302
        assert "/login" in r.headers["Location"]


def test_profile_blank_rch_id_does_not_collide(client, app):
    client.post("/logout")
    for idx in (1, 2):
        client.post("/register", data={
            "full_name": f"Blank RCH {idx}",
            "username": f"blankrch{idx}",
            "email": f"blankrch{idx}@example.com",
            "password": "password123",
            "confirm_password": "password123"
        })
        res = client.post("/profile", data={
            "full_name": f"Blank RCH {idx}",
            "phone_number": "",
            "village": "Village A",
            "district": "Hyderabad",
            "blood_group": "O+",
            "rch_id": "   ",
            "emergency_contact_name": "",
            "emergency_contact_phone": ""
        }, follow_redirects=True)
        assert res.status_code == 200
        assert b"Profile updated successfully" in res.data
        client.post("/logout")


def test_deactivated_user_cannot_login(client, app):
    client.post("/logout")
    with app.app_context():
        u = User(username="inactive_u", email="inactive@example.com", full_name="Inactive", is_active_user=False)
        u.set_password("password123")
        db.session.add(u)
        db.session.commit()
    res = client.post("/login", data={"identifier": "inactive_u", "password": "password123"})
    assert res.status_code == 200
    assert b"deactivated" in res.data

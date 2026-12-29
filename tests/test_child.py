from datetime import date, timedelta
from app.models import db, User, ChildProfile, MotherProfile


def _register_and_login(client, username, email):
    client.post("/logout")
    client.post("/register", data={
        "full_name": username.title(),
        "username": username,
        "email": email,
        "password": "password123",
        "confirm_password": "password123"
    })


def test_child_registration_validation_and_multiple_children(client, app):
    _register_and_login(client, "guardian_multi", "guardian_multi@example.com")

    # Future DOB rejected
    future_dob = (date.today() + timedelta(days=5)).isoformat()
    res = client.post("/child/new", data={
        "full_name": "Future Baby",
        "date_of_birth": future_dob,
        "gender": "male"
    })
    assert b"cannot be in the future" in res.data

    # Invalid birth weight handled gracefully (no 500)
    res = client.post("/child/new", data={
        "full_name": "Bad Weight Baby",
        "date_of_birth": (date.today() - timedelta(days=10)).isoformat(),
        "gender": "female",
        "birth_weight_kg": "heavy"
    })
    assert res.status_code == 200
    assert b"valid number" in res.data

    # Register two children under one guardian with blank RCH IDs
    for name, days_ago, rch in [("Child One", 30, ""), ("Child Two", 200, "   ")]:
        res = client.post("/child/new", data={
            "full_name": name,
            "date_of_birth": (date.today() - timedelta(days=days_ago)).isoformat(),
            "gender": "female",
            "birth_weight_kg": "3.1",
            "rch_child_id": rch
        }, follow_redirects=True)
        assert res.status_code == 200
        assert name.encode() in res.data

    list_res = client.get("/child/")
    assert b"Child One" in list_res.data
    assert b"Child Two" in list_res.data


def test_child_edit_and_guardian_isolation(client, app):
    _register_and_login(client, "guard_a", "guard_a@example.com")
    client.post("/child/new", data={
        "full_name": "Private Baby",
        "date_of_birth": (date.today() - timedelta(days=45)).isoformat(),
        "gender": "male",
        "rch_child_id": "RCH-UNIQUE-001"
    })

    with app.app_context():
        child_a = ChildProfile.query.filter_by(full_name="Private Baby").first()
        assert child_a is not None
        child_a_id = child_a.id

    # Edit own child succeeds
    res = client.post(f"/child/{child_a_id}/edit", data={
        "full_name": "Private Baby Updated",
        "gender": "male",
        "birth_weight_kg": "3.25",
        "birth_place": "PHC Test",
        "blood_group": "B+",
        "rch_child_id": "RCH-UNIQUE-001",
        "pediatrician_or_anm": "Sister A"
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Private Baby Updated" in res.data

    # Another guardian cannot view, edit, schedule, card, or export child A
    _register_and_login(client, "guard_b", "guard_b@example.com")
    assert client.get(f"/child/{child_a_id}").status_code == 403
    assert client.get(f"/child/{child_a_id}/edit").status_code == 403
    assert client.get(f"/vaccination/{child_a_id}").status_code == 403
    assert client.get(f"/vaccination/card/{child_a_id}").status_code == 403
    assert client.get(f"/vaccination/export/{child_a_id}").status_code == 403

    # Duplicate RCH ID handled gracefully without 500
    res_dup = client.post("/child/new", data={
        "full_name": "Dup RCH Baby",
        "date_of_birth": (date.today() - timedelta(days=20)).isoformat(),
        "gender": "female",
        "rch_child_id": "RCH-UNIQUE-001"
    })
    assert res_dup.status_code == 200
    assert b"already exists" in res_dup.data


def test_child_age_calculation_exact_and_future():
    from app.models.child import ChildProfile
    c = ChildProfile(full_name="Age Test", date_of_birth=date(2025, 1, 31), gender="male")
    assert c.calculate_age(ref_date=date(2025, 1, 31)) == "0 days"
    assert c.calculate_age(ref_date=date(2025, 1, 1)) == "0 days"
    assert "year" in c.calculate_age(ref_date=date(2026, 2, 1))

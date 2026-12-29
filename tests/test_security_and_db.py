from datetime import date, timedelta
from app import create_app
from app.config import TestConfig, Config
from app.models import (
    db, User, MotherProfile, Pregnancy, AntenatalCheckup,
    ChildProfile, ChildVaccinationRecord, HealthcareFacility, AuditLog, EmergencyContact
)
from app.services.vaccination_engine import seed_vaccine_reference_schedule


def _create_user(app, username, email, role, password="password123"):
    with app.app_context():
        u = User.query.filter_by(username=username).first()
        if not u:
            u = User(username=username, email=email, full_name=username.title(), role=role)
            u.set_password(password)
            db.session.add(u)
            db.session.flush()
            if role == "mother_guardian":
                db.session.add(MotherProfile(user_id=u.id, district="Hyderabad"))
            db.session.commit()
        return u.id


def test_admin_rbac_dashboard_and_e2e_workflows(client, app):
    mother_id = _create_user(app, "e2e_mother", "e2e_mother@example.com", "mother_guardian")
    worker_id = _create_user(app, "e2e_worker", "e2e_worker@example.com", "health_worker")
    admin_id = _create_user(app, "e2e_admin", "e2e_admin@example.com", "admin")

    # ---- WORKFLOW 1: Mother / Guardian ----
    client.post("/logout")
    res = client.post("/login", data={"identifier": "e2e_mother", "password": "password123"}, follow_redirects=True)
    assert res.status_code == 200

    # Add pregnancy & view EDD/ANC
    lmp = (date.today() - timedelta(days=100)).isoformat()
    res = client.post("/maternal/pregnancy/new", data={
        "last_menstrual_period": lmp, "gravida": "1", "parity": "0", "delivery_facility": "E2E PHC"
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Estimated Delivery Date" in res.data
    assert b"ANC Checkup #1" in res.data

    # Register child & update vaccination record
    dob = (date.today() - timedelta(days=45)).isoformat()
    res = client.post("/child/new", data={
        "full_name": "E2E Baby", "date_of_birth": dob, "gender": "female", "birth_weight_kg": "2.9"
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"E2E Baby" in res.data

    with app.app_context():
        child = ChildProfile.query.filter_by(full_name="E2E Baby").first()
        rec = ChildVaccinationRecord.query.filter_by(child_id=child.id).first()
        preg = Pregnancy.query.filter_by(delivery_facility="E2E PHC").first()
        c1 = preg.checkups.order_by(AntenatalCheckup.checkup_number).first()
        child_id, rec_id, preg_id, c1_id = child.id, rec.id, preg.id, c1.id

    res = client.post(f"/vaccination/record/{rec_id}/update", data={
        "action": "complete", "administered_date": date.today().isoformat(), "facility_name": "E2E PHC"
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"marked as completed" in res.data

    # View analytics dashboard & API
    dash = client.get("/dashboard/")
    assert dash.status_code == 200
    api = client.get("/dashboard/api/chart-data")
    assert api.status_code == 200
    chart_json = api.get_json()
    assert sum(chart_json["vaccination"]["data"]) > 0

    # Mother blocked from admin
    assert client.get("/admin/").status_code == 403
    client.post("/logout")

    # ---- WORKFLOW 2: Health Worker ----
    res = client.post("/login", data={"identifier": "e2e_worker", "password": "password123"}, follow_redirects=True)
    assert res.status_code == 200

    # Health worker views maternal registry & real ANC count
    m_res = client.get("/maternal/")
    assert m_res.status_code == 200
    assert b"0/4 completed" in m_res.data

    # Health worker views pregnancy details & updates ANC checkup
    vp = client.get(f"/maternal/pregnancy/{preg_id}")
    assert vp.status_code == 200
    anc_res = client.post(f"/maternal/pregnancy/{preg_id}/checkup/{c1_id}/record", data={
        "completed_date": date.today().isoformat(),
        "weight_kg": "56.2",
        "bp_systolic": "118",
        "bp_diastolic": "76",
        "hemoglobin_g_dl": "11.5",
        "tetanus_toxoid_dose": "TT-1",
        "iron_folic_acid_tablets": "100",
        "facility_name": "E2E PHC"
    }, follow_redirects=True)
    assert anc_res.status_code == 200
    assert b"ANC Checkup #1 recorded successfully" in anc_res.data

    # Health worker verifies unauthorized admin routes are blocked (403)
    assert client.get("/admin/").status_code == 403
    assert client.post(f"/admin/user/{mother_id}/role", data={"role": "admin"}).status_code == 403
    client.post("/logout")

    # ---- WORKFLOW 3: Administrator ----
    res = client.post("/login", data={"identifier": "e2e_admin", "password": "password123"}, follow_redirects=True)
    assert res.status_code == 200

    admin_res = client.get("/admin/")
    assert admin_res.status_code == 200
    assert b"User Accounts & Permissions" in admin_res.data
    assert b"Audit Trail" in admin_res.data
    assert b"UIP Reference Schedule" in admin_res.data

    # Admin adds facility (immediately verified)
    fac_res = client.post("/facilities/add", data={
        "name": "Admin Verified CHC",
        "facility_type": "chc",
        "address": "Main Rd",
        "district": "Hyderabad",
        "latitude": "17.40",
        "longitude": "78.48",
        "emergency_available": "1",
        "maternal_care_available": "1",
        "vaccination_available": "1",
        "operating_hours": "24/7"
    }, follow_redirects=True)
    assert fac_res.status_code == 200
    assert b"added and verified" in fac_res.data

    with app.app_context():
        fac = HealthcareFacility.query.filter_by(name="Admin Verified CHC").first()
        assert fac is not None and fac.is_verified is True
        fac_id = fac.id

    # Admin toggles verification & verifies audit log created
    tog = client.post(f"/admin/facility/{fac_id}/toggle-verified", follow_redirects=True)
    assert tog.status_code == 200
    with app.app_context():
        assert db.session.get(HealthcareFacility, fac_id).is_verified is False
        assert AuditLog.query.filter_by(action="TOGGLE_FACILITY_VERIFIED").first() is not None

    # Admin cannot self-demote
    self_demote = client.post(f"/admin/user/{admin_id}/role", data={"role": "mother_guardian"}, follow_redirects=True)
    assert b"cannot change your own administrator role" in self_demote.data
    with app.app_context():
        assert db.session.get(User, admin_id).role == "admin"

    # Admin changes another user role
    role_upd = client.post(f"/admin/user/{worker_id}/role", data={"role": "health_worker"}, follow_redirects=True)
    assert role_upd.status_code == 200
    client.post("/logout")


def test_csrf_protection_enforced_when_enabled():
    class CsrfTestConfig(TestConfig):
        WTF_CSRF_ENABLED = True

    csrf_app = create_app(CsrfTestConfig)
    c = csrf_app.test_client()
    # POST without CSRF token must return 400
    r = c.post("/login", data={"identifier": "mother", "password": "password123"})
    assert r.status_code == 400
    assert b"Security Token Expired" in r.data


def test_security_headers_cookie_flags_and_error_pages(client, app):
    r = client.get("/")
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    assert r.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert r.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert app.config.get("SESSION_COOKIE_HTTPONLY") is True
    assert app.config.get("SESSION_COOKIE_SAMESITE") == "Lax"

    # Custom 404 renders base.html safely without TypeError
    r404 = client.get("/this-route-does-not-exist-404")
    assert r404.status_code == 404
    assert b"Page Not Found" in r404.data


def test_sqli_and_xss_safety(client, app):
    # SQLi attempt on login
    r = client.post("/login", data={"identifier": "' OR '1'='1", "password": "' OR '1'='1"})
    assert r.status_code == 200
    assert b"Invalid username/email or password" in r.data

    # SQLi attempt on facility search
    r = client.get("/facilities/api/list?q=' OR 1=1;--")
    assert r.status_code == 200
    assert r.get_json()["count"] == 0

    # XSS payload in child name is escaped by Jinja2
    client.post("/logout")
    client.post("/register", data={
        "full_name": "XSS Test", "username": "xss_u", "email": "xss_u@example.com",
        "password": "password123", "confirm_password": "password123"
    })
    res = client.post("/child/new", data={
        "full_name": "<script>alert(1)</script>",
        "date_of_birth": (date.today() - timedelta(days=10)).isoformat(),
        "gender": "male"
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"<script>alert(1)</script>" not in res.data
    assert b"&lt;script&gt;alert(1)&lt;/script&gt;" in res.data


def test_sqlite_fk_enforcement_rollback_and_seeding_idempotency(app):
    with app.app_context():
        fk_on = db.session.execute(db.text("PRAGMA foreign_keys")).scalar()
        assert fk_on == 1

        # Rollback leaves DB clean
        u = User(username="rollback_u", email="rollback@example.com", full_name="Rollback")
        u.set_password("password123")
        db.session.add(u)
        db.session.flush()
        db.session.rollback()
        assert User.query.filter_by(username="rollback_u").first() is None

        # Seeding vaccine reference schedule twice creates 0 duplicates
        before = db.session.execute(db.text("SELECT COUNT(*) FROM vaccine_references")).scalar()
        created_again = seed_vaccine_reference_schedule()
        after = db.session.execute(db.text("SELECT COUNT(*) FROM vaccine_references")).scalar()
        assert created_again == 0
        assert before == after == 27


def test_homepage_no_fabricated_compliance_rate():
    fresh_app = create_app(TestConfig)
    c = fresh_app.test_client()
    r = c.get("/")
    assert r.status_code == 200
    assert b"0%" in r.data
    assert b"92%" not in r.data


def test_mysql_uri_quoting(monkeypatch):
    import importlib
    import app.config as cfg_mod
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_TYPE", "mysql")
    monkeypatch.setenv("DB_USER", "root")
    monkeypatch.setenv("DB_PASSWORD", "p@ss:word#1")
    monkeypatch.setenv("DB_HOST", "db.local")
    monkeypatch.setenv("DB_PORT", "3306")
    monkeypatch.setenv("DB_NAME", "healthguard_db")
    reloaded = importlib.reload(cfg_mod)
    assert "mysql+pymysql://root:p%40ss%3Aword%231@db.local:3306/healthguard_db?charset=utf8mb4" == reloaded.Config.SQLALCHEMY_DATABASE_URI
    # Restore sqlite config
    monkeypatch.setenv("DATABASE_TYPE", "sqlite")
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    importlib.reload(cfg_mod)

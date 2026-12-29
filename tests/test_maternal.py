import pytest
from datetime import date, timedelta
from app.services.edd_calculator import calculate_edd, get_standard_anc_schedule
from app.models import db, Pregnancy, AntenatalCheckup

def test_edd_calculation():
    # Test LMP date
    lmp = date(2026, 1, 1)
    edd_result = calculate_edd(lmp)

    # Naegele's rule: LMP + 280 days
    expected_edd = lmp + timedelta(days=280)
    assert edd_result["estimated_delivery_date"] == expected_edd
    assert "disclaimer" in edd_result
    assert edd_result["progress_percentage"] >= 0

def test_standard_anc_schedule_generation():
    lmp = date(2026, 1, 1)
    anc_schedule = get_standard_anc_schedule(lmp)

    assert len(anc_schedule) == 4
    assert anc_schedule[0]["checkup_number"] == 1
    assert anc_schedule[1]["checkup_number"] == 2
    assert anc_schedule[2]["checkup_number"] == 3
    assert anc_schedule[3]["checkup_number"] == 4

    # Ensure dates are strictly sequential
    for i in range(1, len(anc_schedule)):
        assert anc_schedule[i]["due_date"] > anc_schedule[i - 1]["due_date"]

def test_pregnancy_registration_and_anc_recording(client, app, test_mother_user_id):
    with app.app_context():
        # Authenticate mother
        with client.session_transaction() as sess:
            sess["_user_id"] = str(test_mother_user_id)
            sess["_fresh"] = True

        lmp_str = (date.today() - timedelta(days=90)).strftime("%Y-%m-%d")
        res = client.post("/maternal/pregnancy/new", data={
            "last_menstrual_period": lmp_str,
            "gravida": "1",
            "parity": "0",
            "delivery_facility": "Test PHC"
        }, follow_redirects=True)
        assert res.status_code == 200

        from app.models import MotherProfile
        mother_profile = MotherProfile.query.filter_by(user_id=test_mother_user_id).first()
        pregnancy = Pregnancy.query.filter_by(mother_id=mother_profile.id).first()
        assert pregnancy is not None
        assert pregnancy.checkups.count() == 4


def test_maternal_validation_and_idor_protection(client, app):
    # Register two mothers
    client.post("/logout")
    client.post("/register", data={
        "full_name": "Mother One", "username": "mat_one", "email": "mat_one@example.com",
        "password": "password123", "confirm_password": "password123"
    })

    # Invalid LMP rejected
    res = client.post("/maternal/pregnancy/new", data={
        "last_menstrual_period": (date.today() + timedelta(days=5)).isoformat(),
        "gravida": "1", "parity": "0"
    })
    assert b"cannot be in the future" in res.data

    # Invalid gravida handled gracefully (no 500)
    res = client.post("/maternal/pregnancy/new", data={
        "last_menstrual_period": (date.today() - timedelta(days=60)).isoformat(),
        "gravida": "abc", "parity": "0"
    })
    assert res.status_code == 200
    assert b"whole number" in res.data

    # Valid pregnancy for Mother One
    lmp = (date.today() - timedelta(days=120)).isoformat()
    client.post("/maternal/pregnancy/new", data={
        "last_menstrual_period": lmp, "gravida": "1", "parity": "0", "delivery_facility": "PHC 1"
    })

    with app.app_context():
        from app.models import User, MotherProfile
        m1 = User.query.filter_by(username="mat_one").first()
        p1 = Pregnancy.query.filter_by(mother_id=m1.mother_profile.id).first()
        c1 = p1.checkups.order_by(AntenatalCheckup.checkup_number).first()
        p1_id, c1_id = p1.id, c1.id

    # Invalid BP/hemoglobin rejected gracefully
    res = client.post(f"/maternal/pregnancy/{p1_id}/checkup/{c1_id}/record", data={
        "completed_date": date.today().isoformat(),
        "bp_systolic": "notanumber"
    })
    assert res.status_code == 200
    assert b"whole number" in res.data

    # High-risk ANC update sets alert tag once (no duplication on re-save)
    for _ in range(2):
        client.post(f"/maternal/pregnancy/{p1_id}/checkup/{c1_id}/record", data={
            "completed_date": date.today().isoformat(),
            "weight_kg": "55.0",
            "bp_systolic": "150",
            "bp_diastolic": "95",
            "hemoglobin_g_dl": "6.5",
            "tetanus_toxoid_dose": "TT-1",
            "iron_folic_acid_tablets": "100"
        }, follow_redirects=True)

    with app.app_context():
        p1_refreshed = db.session.get(Pregnancy, p1_id)
        assert p1_refreshed.high_risk_factors.count("[Alert: High risk flagged during ANC visit]") == 1

    # Mother Two cannot access Mother One's pregnancy or checkup (IDOR blocked)
    client.post("/logout")
    client.post("/register", data={
        "full_name": "Mother Two", "username": "mat_two", "email": "mat_two@example.com",
        "password": "password123", "confirm_password": "password123"
    })
    client.post("/maternal/pregnancy/new", data={
        "last_menstrual_period": lmp, "gravida": "1", "parity": "0"
    })
    with app.app_context():
        from app.models import User
        m2 = User.query.filter_by(username="mat_two").first()
        p2 = Pregnancy.query.filter_by(mother_id=m2.mother_profile.id).first()
        p2_id = p2.id

    assert client.get(f"/maternal/pregnancy/{p1_id}").status_code == 403
    assert client.get(f"/maternal/pregnancy/{p1_id}/checkup/{c1_id}/record").status_code == 403
    assert client.get(f"/maternal/pregnancy/{p2_id}/checkup/{c1_id}/record").status_code == 404

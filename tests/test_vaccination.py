import pytest
from datetime import date, timedelta
from app.models import db, ChildProfile, VaccineReference, ChildVaccinationRecord
from app.services.vaccination_engine import generate_child_vaccination_schedule, get_child_immunization_stats

def test_uip_vaccine_catalog(app):
    with app.app_context():
        catalog = VaccineReference.query.all()
        codes = [v.code for v in catalog]
        assert "BCG" in codes
        assert "OPV_0" in codes
        assert "PENTA_1" in codes
        assert "MR_1" in codes
        assert "DPT_B1" in codes
        assert "TD_10" in codes

def test_child_vaccination_schedule_generation(app, test_mother_user_id):
    with app.app_context():
        child = ChildProfile(
            guardian_user_id=test_mother_user_id,
            full_name="Baby Ananya",
            date_of_birth=date.today() - timedelta(days=60),
            gender="female"
        )
        db.session.add(child)
        db.session.commit()

        # Generate schedule
        records = generate_child_vaccination_schedule(child, commit=True)
        assert len(records) > 15

        # Check due dates match DOB offsets
        bcg_record = ChildVaccinationRecord.query.filter_by(child_id=child.id).join(VaccineReference).filter(VaccineReference.code == "BCG").first()
        assert bcg_record.due_date == child.date_of_birth

        stats = get_child_immunization_stats(child.id)
        assert stats["total"] == len(records)
        assert stats["percentage"] == 0

def test_printable_card_and_csv_export(client, app, test_mother_user_id):
    with app.app_context():
        child = ChildProfile.query.filter_by(guardian_user_id=test_mother_user_id).first()
        assert child is not None

        # Authenticate mother
        with client.session_transaction() as sess:
            sess["_user_id"] = str(test_mother_user_id)
            sess["_fresh"] = True

        # Test printable card
        card_res = client.get(f"/vaccination/card/{child.id}")
        assert card_res.status_code == 200
        assert b"Universal Immunization Programme" in card_res.data
        assert child.full_name.encode() in card_res.data

        # Test CSV export
        csv_res = client.get(f"/vaccination/export/{child.id}")
        assert csv_res.status_code == 200
        assert csv_res.mimetype == "text/csv"
        assert b"Child Name,RCH ID,Date of Birth" in csv_res.data


def test_vaccination_update_validation_undo_and_csv_formula_neutralization(client, app):
    from app.models import User
    client.post("/logout")
    client.post("/register", data={
        "full_name": "Vac Parent", "username": "vac_parent", "email": "vac_parent@example.com",
        "password": "password123", "confirm_password": "password123"
    })
    dob = date.today() - timedelta(days=50)
    client.post("/child/new", data={
        "full_name": "=cmd|' /C calc'!A0",
        "date_of_birth": dob.isoformat(),
        "gender": "female"
    })
    with app.app_context():
        u = User.query.filter_by(username="vac_parent").first()
        child = ChildProfile.query.filter_by(guardian_user_id=u.id).first()
        rec = ChildVaccinationRecord.query.filter_by(child_id=child.id).first()
        child_id, rec_id = child.id, rec.id

    # Invalid date format handled safely
    res = client.post(f"/vaccination/record/{rec_id}/update", data={
        "action": "complete", "administered_date": "not-a-date"
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Invalid administered date format" in res.data

    # Date before DOB rejected
    res = client.post(f"/vaccination/record/{rec_id}/update", data={
        "action": "complete", "administered_date": (dob - timedelta(days=1)).isoformat()
    }, follow_redirects=True)
    assert b"before the child" in res.data

    # Future date rejected
    res = client.post(f"/vaccination/record/{rec_id}/update", data={
        "action": "complete", "administered_date": (date.today() + timedelta(days=2)).isoformat()
    }, follow_redirects=True)
    assert b"cannot be in the future" in res.data

    # Valid completion & AJAX response
    res = client.post(f"/vaccination/record/{rec_id}/update", data={
        "action": "complete",
        "administered_date": date.today().isoformat(),
        "facility_name": "PHC Shamshabad",
        "batch_number": "BATCH-123"
    }, headers={"X-Requested-With": "XMLHttpRequest"})
    assert res.status_code == 200
    assert res.get_json()["status"] == "completed"

    # CSV export neutralizes leading '=' formula
    csv_res = client.get(f"/vaccination/export/{child_id}")
    assert csv_res.status_code == 200
    rows = csv_res.data.decode("utf-8").splitlines()
    assert rows[1].startswith("'=cmd|")

    # Undo completion works and reverts status
    res = client.post(f"/vaccination/record/{rec_id}/update", data={"action": "undo"}, follow_redirects=True)
    assert res.status_code == 200
    with app.app_context():
        refreshed = db.session.get(ChildVaccinationRecord, rec_id)
        assert refreshed.administered_date is None
        assert refreshed.status != "completed"


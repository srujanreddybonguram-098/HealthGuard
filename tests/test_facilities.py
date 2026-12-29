import pytest
from app.services.geo_service import calculate_haversine_distance, find_nearby_facilities
from app.models import db, HealthcareFacility

def test_haversine_distance():
    # Distance between Shamshabad (17.2601, 78.3972) and Hyderabad Charminar (17.3616, 78.4747)
    dist = calculate_haversine_distance(17.2601, 78.3972, 17.3616, 78.4747)
    # Approximate straight-line distance is ~13-14 km
    assert 11.0 < dist < 16.0

def test_facilities_api_endpoint(client, app):
    with app.app_context():
        # Ensure a facility exists
        fac = HealthcareFacility(
            name="Test PHC Central",
            facility_type="phc",
            address="Village Square",
            district="Hyderabad",
            latitude=17.3850,
            longitude=78.4867,
            is_verified=True
        )
        db.session.add(fac)
        db.session.commit()

    res = client.get("/facilities/api/list?lat=17.3850&lng=78.4867&type=all")
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["count"] > 0
    assert "facilities" in data

def test_emergency_hub_renders_indian_numbers(client):
    res = client.get("/emergency/")
    assert res.status_code == 200
    assert b"112" in res.data
    assert b"108" in res.data
    assert b"102" in res.data
    assert b"Janani Shishu Suraksha Karyakram" in res.data


def test_facilities_invalid_coords_and_emergency_filter(client, app):
    with app.app_context():
        if not HealthcareFacility.query.filter_by(name="Test Emergency PHC").first():
            fac = HealthcareFacility(
                name="Test Emergency PHC",
                facility_type="phc",
                address="Highway Road",
                district="Ranga Reddy",
                latitude=17.2601,
                longitude=78.3972,
                emergency_available=True,
                is_verified=True
            )
            db.session.add(fac)
            db.session.commit()

    # Invalid coords return 400 JSON instead of 500 crash
    r = client.get("/facilities/api/list?lat=abc&lng=xyz")
    assert r.status_code == 400
    assert r.get_json()["success"] is False

    # Out-of-range coords return 400
    r = client.get("/facilities/api/list?lat=999&lng=78.4")
    assert r.status_code == 400

    # Partial coords return 400
    r = client.get("/facilities/api/list?lat=17.3")
    assert r.status_code == 400

    # Emergency filter returns facilities with emergency_available=True
    r = client.get("/facilities/api/list?type=emergency")
    assert r.status_code == 200
    data = r.get_json()
    assert data["count"] >= 1
    assert any(f["name"] == "Test Emergency PHC" for f in data["facilities"])

    # No results search handled cleanly
    r = client.get("/facilities/api/list?q=NoSuchFacilityXYZ999")
    assert r.status_code == 200
    assert r.get_json()["count"] == 0


def test_emergency_personal_contact_validation(client, app):
    client.post("/logout")
    client.post("/register", data={
        "full_name": "Em Contact User", "username": "em_user", "email": "em_user@example.com",
        "password": "password123", "confirm_password": "password123"
    })
    # javascript: URI rejected
    res = client.post("/emergency/contact/new", data={
        "name": "Bad Contact",
        "phone_number": "javascript:alert(1)",
        "relationship": "Neighbor"
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"tel:javascript:alert(1)" not in res.data
    assert b"valid phone number" in res.data

    # Valid contact saved & deletable
    res = client.post("/emergency/contact/new", data={
        "name": "ASHA Didi",
        "phone_number": "+91 98765 43210",
        "relationship": "ASHA Worker"
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"ASHA Didi" in res.data
    assert b"tel:+91 98765 43210" in res.data

from datetime import datetime, timezone
from app.models import db

class HealthcareFacility(db.Model):
    """Verified healthcare facility for rural & urban maternal and child care."""
    __tablename__ = "healthcare_facilities"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    facility_type = db.Column(db.String(40), default="phc", nullable=False)  # hospital, phc, chc, clinic, pharmacy, emergency
    address = db.Column(db.String(255), nullable=False)
    district = db.Column(db.String(100), nullable=False, index=True)
    state = db.Column(db.String(100), default="Telangana", nullable=False)
    pincode = db.Column(db.String(10), nullable=True)
    phone = db.Column(db.String(30), nullable=True)
    emergency_available = db.Column(db.Boolean, default=False, nullable=False)
    maternal_care_available = db.Column(db.Boolean, default=True, nullable=False)
    vaccination_available = db.Column(db.Boolean, default=True, nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    operating_hours = db.Column(db.String(100), default="24/7 or 9:00 AM - 5:00 PM", nullable=False)
    services_offered = db.Column(db.Text, nullable=True)
    is_verified = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self, user_lat=None, user_lng=None):
        """Serialize facility data for Leaflet map and JSON APIs."""
        distance_str = None
        if user_lat is not None and user_lng is not None:
            from app.services.geo_service import calculate_haversine_distance
            dist_km = calculate_haversine_distance(user_lat, user_lng, self.latitude, self.longitude)
            distance_str = f"{dist_km:.1f} km"

        return {
            "id": self.id,
            "name": self.name,
            "type": self.facility_type,
            "address": self.address,
            "district": self.district,
            "state": self.state,
            "pincode": self.pincode,
            "phone": self.phone or "N/A",
            "emergency": self.emergency_available,
            "maternal_care": self.maternal_care_available,
            "vaccination": self.vaccination_available,
            "coordinates": {
                "lat": self.latitude,
                "lng": self.longitude
            },
            "operating_hours": self.operating_hours,
            "services": self.services_offered,
            "distance": distance_str or "Nearby"
        }

    def __repr__(self):
        return f"<HealthcareFacility ID={self.id} Name='{self.name}' Type='{self.facility_type}'>"


class EmergencyContact(db.Model):
    """Emergency contacts directory, including verified Indian emergency hotlines and personal guardians."""
    __tablename__ = "emergency_contacts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    name = db.Column(db.String(120), nullable=False)
    relationship_or_type = db.Column(db.String(60), nullable=False)  # National Hotline, ASHA Worker, ANM, Spouse, Relative
    phone_number = db.Column(db.String(30), nullable=False)
    is_toll_free = db.Column(db.Boolean, default=False, nullable=False)
    description = db.Column(db.Text, nullable=True)
    is_national = db.Column(db.Boolean, default=False, nullable=False)

    user = db.relationship("User", backref="personal_emergency_contacts")

    def __repr__(self):
        return f"<EmergencyContact '{self.name}' ({self.phone_number})>"

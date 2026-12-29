from datetime import datetime, timezone
from app.models import db

class VaccineReference(db.Model):
    """Authoritative reference schedule under the Indian Universal Immunization Programme (UIP)."""
    __tablename__ = "vaccine_references"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    disease_prevented = db.Column(db.String(255), nullable=False)
    target_period = db.Column(db.String(50), nullable=False)  # Birth, 6 Weeks, 10 Weeks, 14 Weeks, 9-12 Months, 16-24 Months, 5-6 Years
    recommended_age_days = db.Column(db.Integer, nullable=False)
    dose_label = db.Column(db.String(50), default="Single Dose", nullable=False)
    route = db.Column(db.String(100), nullable=True)  # Intramuscular, Oral, Intradermal
    description = db.Column(db.Text, nullable=True)
    clinical_notes = db.Column(db.Text, nullable=True)
    source_authority = db.Column(
        db.String(255),
        default="Ministry of Health and Family Welfare (MoHFW), Govt. of India - Universal Immunization Programme (UIP)",
        nullable=False
    )
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    def __repr__(self):
        return f"<VaccineReference {self.code}: {self.name}>"


class ChildVaccinationRecord(db.Model):
    """Personalized vaccination record for a registered child."""
    __tablename__ = "child_vaccination_records"

    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey("child_profiles.id", ondelete="CASCADE"), nullable=False)
    vaccine_id = db.Column(db.Integer, db.ForeignKey("vaccine_references.id", ondelete="RESTRICT"), nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default="upcoming", nullable=False)  # completed, due, overdue, upcoming, missed
    administered_date = db.Column(db.Date, nullable=True)
    administered_by = db.Column(db.String(100), nullable=True)
    batch_number = db.Column(db.String(64), nullable=True)
    facility_name = db.Column(db.String(150), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    vaccine = db.relationship("VaccineReference", backref="records")

    @property
    def is_completed(self):
        return self.status == "completed"

    def __repr__(self):
        return f"<VaccinationRecord Child={self.child_id} Vaccine={self.vaccine_id} Status={self.status}>"

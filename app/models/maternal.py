from datetime import datetime, timezone
from app.models import db

class MotherProfile(db.Model):
    """Profile of a registered mother or expectant mother."""
    __tablename__ = "mother_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    rch_id = db.Column(db.String(32), unique=True, nullable=True, index=True)  # Reproductive & Child Health ID
    aadhar_last4 = db.Column(db.String(4), nullable=True)
    date_of_birth = db.Column(db.Date, nullable=True)
    blood_group = db.Column(db.String(10), nullable=True)
    village = db.Column(db.String(100), nullable=True)
    district = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), default="Telangana", nullable=False)
    emergency_contact_name = db.Column(db.String(100), nullable=True)
    emergency_contact_phone = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    pregnancies = db.relationship("Pregnancy", backref="mother", lazy="dynamic", cascade="all, delete-orphan")
    children = db.relationship("ChildProfile", backref="mother_profile", lazy="dynamic")

    def __repr__(self):
        return f"<MotherProfile ID={self.id} UserID={self.user_id}>"


class Pregnancy(db.Model):
    """Maternal pregnancy record with estimated delivery date (EDD) tracking."""
    __tablename__ = "pregnancies"

    id = db.Column(db.Integer, primary_key=True)
    mother_id = db.Column(db.Integer, db.ForeignKey("mother_profiles.id", ondelete="CASCADE"), nullable=False)
    last_menstrual_period = db.Column(db.Date, nullable=False)
    estimated_delivery_date = db.Column(db.Date, nullable=False)  # Clinically an estimate per Naegele's rule
    actual_delivery_date = db.Column(db.Date, nullable=True)
    gravida = db.Column(db.Integer, default=1, nullable=False)
    parity = db.Column(db.Integer, default=0, nullable=False)
    status = db.Column(db.String(30), default="active", nullable=False)  # active, delivered, complicated
    high_risk_factors = db.Column(db.Text, nullable=True)
    delivery_facility = db.Column(db.String(150), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    checkups = db.relationship("AntenatalCheckup", backref="pregnancy", lazy="dynamic", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Pregnancy ID={self.id} Mother={self.mother_id} EDD={self.estimated_delivery_date}>"


class AntenatalCheckup(db.Model):
    """Antenatal Care (ANC) checkup record following MoHFW / WHO guidelines (minimum 4 checkups)."""
    __tablename__ = "antenatal_checkups"

    id = db.Column(db.Integer, primary_key=True)
    pregnancy_id = db.Column(db.Integer, db.ForeignKey("pregnancies.id", ondelete="CASCADE"), nullable=False)
    checkup_number = db.Column(db.Integer, nullable=False)  # 1, 2, 3, 4, etc.
    scheduled_date = db.Column(db.Date, nullable=False)
    completed_date = db.Column(db.Date, nullable=True)
    gestational_age_weeks = db.Column(db.Integer, nullable=True)
    weight_kg = db.Column(db.Float, nullable=True)
    bp_systolic = db.Column(db.Integer, nullable=True)
    bp_diastolic = db.Column(db.Integer, nullable=True)
    hemoglobin_g_dl = db.Column(db.Float, nullable=True)
    tetanus_toxoid_dose = db.Column(db.String(30), nullable=True)  # TT-1, TT-2, TT-Booster
    iron_folic_acid_tablets = db.Column(db.Integer, default=0, nullable=False)
    fetal_heart_rate_bpm = db.Column(db.Integer, nullable=True)
    fundal_height_cm = db.Column(db.Float, nullable=True)
    high_risk_flag = db.Column(db.Boolean, default=False, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    conducted_by = db.Column(db.String(100), nullable=True)
    facility_name = db.Column(db.String(150), nullable=True)

    @property
    def is_completed(self):
        return self.completed_date is not None

    def __repr__(self):
        return f"<ANC Checkup #{self.checkup_number} Pregnancy={self.pregnancy_id} Completed={self.is_completed}>"

import calendar
from datetime import datetime, date, timezone
from app.models import db

class ChildProfile(db.Model):
    """Child healthcare profile for infant and child immunization and developmental tracking."""
    __tablename__ = "child_profiles"

    id = db.Column(db.Integer, primary_key=True)
    guardian_user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    mother_id = db.Column(db.Integer, db.ForeignKey("mother_profiles.id", ondelete="SET NULL"), nullable=True)
    full_name = db.Column(db.String(100), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(10), nullable=False)  # male, female, other
    birth_weight_kg = db.Column(db.Float, nullable=True)
    birth_place = db.Column(db.String(100), default="Government Hospital", nullable=True)
    blood_group = db.Column(db.String(10), nullable=True)
    rch_child_id = db.Column(db.String(32), unique=True, nullable=True, index=True)
    pediatrician_or_anm = db.Column(db.String(100), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    vaccination_records = db.relationship(
        "ChildVaccinationRecord",
        backref="child",
        lazy="dynamic",
        cascade="all, delete-orphan",
        order_by="ChildVaccinationRecord.due_date"
    )

    def calculate_age(self, ref_date=None):
        """Calculate age in years, months, and days from date of birth."""
        if not ref_date:
            ref_date = date.today()

        dob = self.date_of_birth
        if ref_date < dob:
            return "0 days"

        years = ref_date.year - dob.year
        months = ref_date.month - dob.month
        days = ref_date.day - dob.day

        if days < 0:
            months -= 1
            prev_month = ref_date.month - 1 if ref_date.month > 1 else 12
            prev_year = ref_date.year if ref_date.month > 1 else ref_date.year - 1
            days += calendar.monthrange(prev_year, prev_month)[1]
        if months < 0:
            years -= 1
            months += 12

        if years >= 1:
            return f"{years} year{'s' if years > 1 else ''}" + (f" {months} mo" if months > 0 else "")
        elif months >= 1:
            return f"{months} month{'s' if months > 1 else ''}" + (f" {days} d" if days > 0 else "")
        else:
            return f"{days} day{'s' if days != 1 else ''}"

    @property
    def age_in_days(self):
        return (date.today() - self.date_of_birth).days

    @property
    def age_display(self):
        return self.calculate_age()

    def __repr__(self):
        return f"<ChildProfile ID={self.id} Name='{self.full_name}' DOB={self.date_of_birth}>"

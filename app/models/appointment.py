from datetime import datetime, timezone
from app.models import db

class Appointment(db.Model):
    """Clinical healthcare appointment record."""
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    child_id = db.Column(db.Integer, db.ForeignKey("child_profiles.id", ondelete="SET NULL"), nullable=True)
    pregnancy_id = db.Column(db.Integer, db.ForeignKey("pregnancies.id", ondelete="SET NULL"), nullable=True)
    title = db.Column(db.String(120), nullable=False)
    appointment_type = db.Column(db.String(40), default="maternal_checkup", nullable=False)  # maternal_checkup, child_vaccination, general_care
    appointment_date = db.Column(db.DateTime, nullable=False)
    facility_name = db.Column(db.String(150), nullable=False)
    doctor_or_worker = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(20), default="scheduled", nullable=False)  # scheduled, completed, cancelled
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    child = db.relationship("ChildProfile", backref="appointments")
    pregnancy = db.relationship("Pregnancy", backref="appointments")

    def __repr__(self):
        return f"<Appointment ID={self.id} Title='{self.title}' Date={self.appointment_date}>"


class Reminder(db.Model):
    """Persistent notification and reminder for mothers and caregivers."""
    __tablename__ = "reminders"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    child_id = db.Column(db.Integer, db.ForeignKey("child_profiles.id", ondelete="CASCADE"), nullable=True)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    reminder_type = db.Column(db.String(40), default="vaccination", nullable=False)  # vaccination, anc_checkup, nutrition, health_tip
    due_date = db.Column(db.Date, nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    is_dismissed = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    child = db.relationship("ChildProfile", backref="reminders")

    def __repr__(self):
        return f"<Reminder ID={self.id} User={self.user_id} Due={self.due_date}>"

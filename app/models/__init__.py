from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this healthcare service."
login_manager.login_message_category = "info"

# Import models so they are registered with SQLAlchemy
from app.models.user import User, AuditLog
from app.models.maternal import MotherProfile, Pregnancy, AntenatalCheckup
from app.models.child import ChildProfile
from app.models.vaccine import VaccineReference, ChildVaccinationRecord
from app.models.appointment import Appointment, Reminder
from app.models.facility import HealthcareFacility, EmergencyContact

__all__ = [
    "db",
    "login_manager",
    "User",
    "AuditLog",
    "MotherProfile",
    "Pregnancy",
    "AntenatalCheckup",
    "ChildProfile",
    "VaccineReference",
    "ChildVaccinationRecord",
    "Appointment",
    "Reminder",
    "HealthcareFacility",
    "EmergencyContact",
]

from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.models import db, login_manager

class User(UserMixin, db.Model):
    """User account model with role-based access control."""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    phone_number = db.Column(db.String(20), nullable=True)
    role = db.Column(db.String(30), default="mother_guardian", nullable=False)  # mother_guardian, health_worker, admin
    is_active_user = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    mother_profile = db.relationship("MotherProfile", backref="user", uselist=False, cascade="all, delete-orphan")
    children = db.relationship("ChildProfile", backref="guardian", lazy="dynamic")
    appointments = db.relationship("Appointment", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    reminders = db.relationship("Reminder", backref="user", lazy="dynamic", cascade="all, delete-orphan")

    def set_password(self, password):
        """Securely hash and set user password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify entered password against stored hash."""
        return check_password_hash(self.password_hash, password)

    def has_role(self, *roles):
        """Check if user belongs to one of the specified roles."""
        return self.role in roles

    @property
    def is_active(self):
        return self.is_active_user

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class AuditLog(db.Model):
    """Audit log for recording healthcare record changes and authorized actions."""
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    user = db.relationship("User", backref="audit_logs")

    def __repr__(self):
        return f"<AuditLog {self.action} by User {self.user_id} at {self.timestamp}>"

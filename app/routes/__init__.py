from app.routes.auth import auth_bp
from app.routes.main import main_bp
from app.routes.maternal import maternal_bp
from app.routes.child import child_bp
from app.routes.vaccination import vaccination_bp
from app.routes.facilities import facilities_bp
from app.routes.emergency import emergency_bp
from app.routes.dashboard import dashboard_bp
from app.routes.admin import admin_bp

__all__ = [
    "auth_bp",
    "main_bp",
    "maternal_bp",
    "child_bp",
    "vaccination_bp",
    "facilities_bp",
    "emergency_bp",
    "dashboard_bp",
    "admin_bp"
]

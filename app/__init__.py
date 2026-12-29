from datetime import datetime, timezone
from flask import Flask, render_template, jsonify, request
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect, CSRFError
from sqlalchemy import event
from sqlalchemy.engine import Engine
from app.config import Config
from app.models import db, login_manager

migrate = Migrate()
csrf = CSRFProtect()


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    """Enable SQLite foreign key enforcement on every connection."""
    if dbapi_connection.__class__.__module__.startswith("sqlite3"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_app(config_class=Config):
    """Application factory for HealthGuard."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db, directory=str(Config.BASE_DIR / "database" / "migrations"))

    # Register Blueprints
    from app.routes import (
        auth_bp,
        main_bp,
        maternal_bp,
        child_bp,
        vaccination_bp,
        facilities_bp,
        emergency_bp,
        dashboard_bp,
        admin_bp
    )

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(maternal_bp)
    app.register_blueprint(child_bp)
    app.register_blueprint(vaccination_bp)
    app.register_blueprint(facilities_bp)
    app.register_blueprint(emergency_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)

    # Security response headers
    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "geolocation=(self)")
        return response

    # Error handlers
    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        if request.path.startswith("/facilities/api/") or request.path.startswith("/dashboard/api/"):
            return jsonify({"success": False, "error": "Invalid or missing CSRF token."}), 400
        return render_template(
            "errors/error.html",
            code=400,
            title="Security Token Expired",
            message="Your form session expired or the security token was invalid. Please refresh the page and try again."
        ), 400

    @app.errorhandler(403)
    def handle_forbidden(error):
        return render_template(
            "errors/error.html",
            code=403,
            title="Access Denied",
            message="You do not have permission to view or modify this healthcare resource."
        ), 403

    @app.errorhandler(404)
    def handle_not_found(error):
        return render_template(
            "errors/error.html",
            code=404,
            title="Page Not Found",
            message="The page or record you are looking for could not be found."
        ), 404

    @app.errorhandler(500)
    def handle_internal_error(error):
        db.session.rollback()
        return render_template(
            "errors/error.html",
            code=500,
            title="Something Went Wrong",
            message="An unexpected error occurred while processing your request. Please try again later."
        ), 500

    # Global context processors
    @app.context_processor
    def inject_global_vars():
        return {
            "current_year": datetime.now(timezone.utc).year,
            "emergency_numbers": Config.EMERGENCY_NUMBERS,
            "immunization_authority": Config.IMMUNIZATION_AUTHORITY,
            "schedule_review_date": Config.SCHEDULE_REVIEW_DATE
        }

    # Custom Jinja filters
    @app.template_filter("format_date")
    def format_date(value, format="%d %b %Y"):
        if value is None:
            return ""
        return value.strftime(format)

    # Initialize tables and seed references
    with app.app_context():
        db.create_all()
        # Seed vaccine references
        try:
            from app.services.vaccination_engine import seed_vaccine_reference_schedule
            seed_vaccine_reference_schedule()
        except Exception as e:
            app.logger.warning(f"Could not auto-seed vaccines: {e}")

    return app

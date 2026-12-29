from flask import Blueprint, render_template
from app.models import HealthcareFacility, ChildProfile, ChildVaccinationRecord, MotherProfile

main_bp = Blueprint("main", __name__)

@main_bp.route("/")
def index():
    """HealthGuard landing page preserving and enhancing original mobile-first design."""
    # Query database for realistic metrics
    total_facilities = HealthcareFacility.query.filter_by(is_verified=True).count()
    total_children = ChildProfile.query.count()
    total_mothers = MotherProfile.query.count()

    # Calculate real vaccination compliance (never invent fallback numbers)
    total_records = ChildVaccinationRecord.query.count()
    completed_records = ChildVaccinationRecord.query.filter_by(status="completed").count()
    compliance_rate = int((completed_records / total_records * 100)) if total_records > 0 else 0

    # Fetch top 4 featured emergency facilities for quick access
    featured_facilities = HealthcareFacility.query.filter_by(emergency_available=True).limit(4).all()

    return render_template(
        "main/index.html",
        total_facilities=total_facilities,
        total_children=total_children,
        total_mothers=total_mothers,
        compliance_rate=compliance_rate,
        featured_facilities=featured_facilities
    )

@main_bp.route("/services")
def services():
    return render_template("main/services.html")

@main_bp.route("/how-it-works")
def how_it_works():
    return render_template("main/how_it_works.html")

@main_bp.route("/disclaimer")
def disclaimer():
    return render_template("main/disclaimer.html")

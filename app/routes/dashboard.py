from datetime import date
from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from app.models import (
    db, MotherProfile, Pregnancy, AntenatalCheckup,
    ChildProfile, ChildVaccinationRecord, HealthcareFacility
)

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")

@dashboard_bp.route("/")
@login_required
def index():
    """Healthcare analytics dashboard backed by database queries and Chart.js."""
    total_mothers = MotherProfile.query.count()
    active_pregnancies = Pregnancy.query.filter_by(status="active").count()
    total_children = ChildProfile.query.count()
    total_facilities = HealthcareFacility.query.count()

    # Vaccination status aggregates
    total_vac_records = ChildVaccinationRecord.query.count()
    completed_vac = ChildVaccinationRecord.query.filter_by(status="completed").count()
    due_vac = ChildVaccinationRecord.query.filter_by(status="due").count()
    overdue_vac = ChildVaccinationRecord.query.filter_by(status="overdue").count()
    upcoming_vac = ChildVaccinationRecord.query.filter_by(status="upcoming").count()

    vaccine_stats = {
        "total": total_vac_records,
        "completed": completed_vac,
        "due": due_vac,
        "overdue": overdue_vac,
        "upcoming": upcoming_vac,
        "completion_rate": int((completed_vac / total_vac_records * 100)) if total_vac_records > 0 else 0
    }

    # ANC Checkup completion metrics
    anc_counts = {
        "ANC 1": AntenatalCheckup.query.filter_by(checkup_number=1).filter(AntenatalCheckup.completed_date.isnot(None)).count(),
        "ANC 2": AntenatalCheckup.query.filter_by(checkup_number=2).filter(AntenatalCheckup.completed_date.isnot(None)).count(),
        "ANC 3": AntenatalCheckup.query.filter_by(checkup_number=3).filter(AntenatalCheckup.completed_date.isnot(None)).count(),
        "ANC 4": AntenatalCheckup.query.filter_by(checkup_number=4).filter(AntenatalCheckup.completed_date.isnot(None)).count(),
    }

    # Child Age group distribution
    children = ChildProfile.query.all()
    today = date.today()
    age_groups = {
        "0 - 6 Months": 0,
        "6 - 12 Months": 0,
        "1 - 2 Years": 0,
        "2 - 5 Years": 0,
        "5+ Years": 0
    }

    for c in children:
        days = (today - c.date_of_birth).days
        if days < 180:
            age_groups["0 - 6 Months"] += 1
        elif days < 365:
            age_groups["6 - 12 Months"] += 1
        elif days < 730:
            age_groups["1 - 2 Years"] += 1
        elif days < 1825:
            age_groups["2 - 5 Years"] += 1
        else:
            age_groups["5+ Years"] += 1

    # Facility breakdown
    facility_types = {
        "Primary Health Centres (PHC)": HealthcareFacility.query.filter_by(facility_type="phc").count(),
        "Hospitals": HealthcareFacility.query.filter_by(facility_type="hospital").count(),
        "Community Health Centres (CHC)": HealthcareFacility.query.filter_by(facility_type="chc").count(),
        "Clinics": HealthcareFacility.query.filter_by(facility_type="clinic").count(),
        "Pharmacies": HealthcareFacility.query.filter_by(facility_type="pharmacy").count(),
    }

    return render_template(
        "dashboard/index.html",
        total_mothers=total_mothers,
        active_pregnancies=active_pregnancies,
        total_children=total_children,
        total_facilities=total_facilities,
        vaccine_stats=vaccine_stats,
        anc_counts=anc_counts,
        age_groups=age_groups,
        facility_types=facility_types
    )

@dashboard_bp.route("/api/chart-data")
@login_required
def chart_data():
    """API endpoint providing real-time aggregates for dynamic Chart.js rendering."""
    # Vaccination breakdown
    vac_completed = ChildVaccinationRecord.query.filter_by(status="completed").count()
    vac_due = ChildVaccinationRecord.query.filter_by(status="due").count()
    vac_overdue = ChildVaccinationRecord.query.filter_by(status="overdue").count()
    vac_upcoming = ChildVaccinationRecord.query.filter_by(status="upcoming").count()

    # ANC Checkups
    anc1 = AntenatalCheckup.query.filter_by(checkup_number=1).filter(AntenatalCheckup.completed_date.isnot(None)).count()
    anc2 = AntenatalCheckup.query.filter_by(checkup_number=2).filter(AntenatalCheckup.completed_date.isnot(None)).count()
    anc3 = AntenatalCheckup.query.filter_by(checkup_number=3).filter(AntenatalCheckup.completed_date.isnot(None)).count()
    anc4 = AntenatalCheckup.query.filter_by(checkup_number=4).filter(AntenatalCheckup.completed_date.isnot(None)).count()

    return jsonify({
        "vaccination": {
            "labels": ["Completed", "Due Soon", "Overdue", "Upcoming"],
            "data": [vac_completed, vac_due, vac_overdue, vac_upcoming],
            "colors": ["#28a745", "#ffc107", "#dc3545", "#2c5aa0"]
        },
        "anc": {
            "labels": ["ANC 1 (≤12 Wks)", "ANC 2 (14-26 Wks)", "ANC 3 (28-34 Wks)", "ANC 4 (36 Wks+)"],
            "data": [anc1, anc2, anc3, anc4],
            "color": "#20c997"
        }
    })

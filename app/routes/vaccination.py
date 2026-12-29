import csv
import io
import re
from datetime import datetime, date
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, Response, jsonify
from flask_login import login_required, current_user
from app.models import db, ChildProfile, ChildVaccinationRecord, VaccineReference, AuditLog
from app.services.vaccination_engine import (
    recalculate_child_vaccination_statuses,
    get_child_immunization_stats,
    generate_child_vaccination_schedule,
    UIP_SOURCE_CITATION
)

vaccination_bp = Blueprint("vaccination", __name__, url_prefix="/vaccination")

VALID_FILTERS = {"all", "completed", "due", "overdue", "upcoming"}


def _csv_safe(value) -> str:
    """Prevent CSV formula injection in spreadsheet applications."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text

@vaccination_bp.route("/")
@login_required
def index():
    """Default vaccination view: selects first child or prompts registration."""
    if current_user.has_role("health_worker", "admin"):
        children = ChildProfile.query.order_by(ChildProfile.created_at.desc()).all()
    else:
        children = ChildProfile.query.filter_by(guardian_user_id=current_user.id).all()

    if not children:
        flash("Please register a child to view and manage vaccination schedules.", "info")
        return redirect(url_for("child.new_child"))

    return redirect(url_for("vaccination.child_schedule", child_id=children[0].id))

@vaccination_bp.route("/<int:child_id>")
@login_required
def child_schedule(child_id: int):
    """Render individualized vaccination schedule timeline preserving original visual layout."""
    child = db.get_or_404(ChildProfile, child_id)

    # Authorization
    if child.guardian_user_id != current_user.id and not current_user.has_role("health_worker", "admin"):
        abort(403)

    # Ensure all UIP vaccines are registered for this child
    generate_child_vaccination_schedule(child, commit=True)
    recalculate_child_vaccination_statuses(child.id)
    stats = get_child_immunization_stats(child.id)

    # Group records by target period
    records = ChildVaccinationRecord.query.filter_by(child_id=child.id).join(VaccineReference).order_by(VaccineReference.recommended_age_days).all()

    grouped_records = {}
    periods_order = ["Birth", "6 Weeks", "10 Weeks", "14 Weeks", "9-12 Months", "16-24 Months", "5-6 Years", "10 Years", "16 Years"]
    for period in periods_order:
        grouped_records[period] = []

    for r in records:
        period = r.vaccine.target_period
        if period not in grouped_records:
            grouped_records[period] = []
        grouped_records[period].append(r)

    # Filter option (all, completed, due, overdue, upcoming)
    active_filter = (request.args.get("filter") or "all").strip().lower()
    if active_filter not in VALID_FILTERS:
        active_filter = "all"

    # Get sibling children for dropdown switcher
    if current_user.has_role("health_worker", "admin"):
        sibling_children = ChildProfile.query.order_by(ChildProfile.full_name).limit(50).all()
    else:
        sibling_children = ChildProfile.query.filter_by(guardian_user_id=current_user.id).all()

    return render_template(
        "vaccination/schedule.html",
        child=child,
        stats=stats,
        grouped_records=grouped_records,
        active_filter=active_filter,
        sibling_children=sibling_children,
        uip_source=UIP_SOURCE_CITATION
    )

@vaccination_bp.route("/record/<int:record_id>/update", methods=["POST"])
@login_required
def update_record(record_id: int):
    """Mark a vaccine completed or record clinical administration details."""
    record = db.get_or_404(ChildVaccinationRecord, record_id)
    child = record.child

    if child.guardian_user_id != current_user.id and not current_user.has_role("health_worker", "admin"):
        abort(403)

    action = (request.form.get("action") or "complete").strip().lower()
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    if action == "complete":
        admin_date_str = (request.form.get("administered_date") or "").strip()
        if admin_date_str:
            try:
                administered_date = datetime.strptime(admin_date_str, "%Y-%m-%d").date()
            except ValueError:
                msg = "Invalid administered date format. Please use YYYY-MM-DD."
                if is_ajax:
                    return jsonify({"success": False, "message": msg}), 400
                flash(msg, "danger")
                return redirect(url_for("vaccination.child_schedule", child_id=child.id))
        else:
            administered_date = date.today()

        if administered_date > date.today():
            msg = "Administered date cannot be in the future."
            if is_ajax:
                return jsonify({"success": False, "message": msg}), 400
            flash(msg, "warning")
            return redirect(url_for("vaccination.child_schedule", child_id=child.id))

        if administered_date < child.date_of_birth:
            msg = "Administered date cannot be before the child's Date of Birth."
            if is_ajax:
                return jsonify({"success": False, "message": msg}), 400
            flash(msg, "warning")
            return redirect(url_for("vaccination.child_schedule", child_id=child.id))

        record.administered_date = administered_date
        record.status = "completed"
        record.administered_by = (request.form.get("administered_by") or current_user.full_name).strip()[:100]
        record.batch_number = (request.form.get("batch_number") or "").strip()[:64] or None
        record.facility_name = (request.form.get("facility_name") or "Primary Health Centre").strip()[:150]
        record.notes = (request.form.get("notes") or "").strip() or None

        log = AuditLog(
            user_id=current_user.id,
            action="VACCINE_COMPLETED",
            details=f"Administered {record.vaccine.name} to {child.full_name} on {administered_date}",
            ip_address=request.remote_addr
        )
        db.session.add(log)
        db.session.commit()

        if is_ajax:
            return jsonify({
                "success": True,
                "message": f"{record.vaccine.name} marked as completed.",
                "status": "completed",
                "administered_date": administered_date.strftime("%d %b %Y")
            })

        flash(f"{record.vaccine.name} marked as completed for {child.full_name}.", "success")
    elif action == "undo":
        record.administered_date = None
        record.administered_by = None
        record.batch_number = None
        record.facility_name = None
        record.notes = None
        recalculate_child_vaccination_statuses(child.id)
        log = AuditLog(
            user_id=current_user.id,
            action="VACCINE_UNDO",
            details=f"Reverted completion of {record.vaccine.name} for {child.full_name}",
            ip_address=request.remote_addr
        )
        db.session.add(log)
        db.session.commit()
        flash(f"{record.vaccine.name} completion reverted.", "info")
    else:
        flash("Invalid vaccination action.", "warning")

    return redirect(url_for("vaccination.child_schedule", child_id=child.id))

@vaccination_bp.route("/card/<int:child_id>")
@login_required
def immunization_card(child_id: int):
    """Render high-contrast, printable official immunization card for the child."""
    child = db.get_or_404(ChildProfile, child_id)
    if child.guardian_user_id != current_user.id and not current_user.has_role("health_worker", "admin"):
        abort(403)

    records = ChildVaccinationRecord.query.filter_by(child_id=child.id).join(VaccineReference).order_by(VaccineReference.recommended_age_days).all()
    stats = get_child_immunization_stats(child.id)

    return render_template(
        "vaccination/card_print.html",
        child=child,
        records=records,
        stats=stats,
        print_date=date.today(),
        uip_source=UIP_SOURCE_CITATION
    )

@vaccination_bp.route("/export/<int:child_id>")
@login_required
def export_csv(child_id: int):
    """Export vaccination record to CSV format."""
    child = db.get_or_404(ChildProfile, child_id)
    if child.guardian_user_id != current_user.id and not current_user.has_role("health_worker", "admin"):
        abort(403)

    records = ChildVaccinationRecord.query.filter_by(child_id=child.id).join(VaccineReference).order_by(VaccineReference.recommended_age_days).all()

    output = io.StringIO()
    writer = csv.writer(output)

    # Headers
    writer.writerow([
        "Child Name",
        "RCH ID",
        "Date of Birth",
        "Vaccine Code",
        "Vaccine Name",
        "Target Age Period",
        "Scheduled Due Date",
        "Status",
        "Administered Date",
        "Administered By",
        "Batch Number",
        "Facility Name"
    ])

    for r in records:
        writer.writerow([
            _csv_safe(child.full_name),
            _csv_safe(child.rch_child_id or "N/A"),
            child.date_of_birth.strftime("%Y-%m-%d"),
            _csv_safe(r.vaccine.code),
            _csv_safe(r.vaccine.name),
            _csv_safe(r.vaccine.target_period),
            r.due_date.strftime("%Y-%m-%d"),
            r.status.upper(),
            r.administered_date.strftime("%Y-%m-%d") if r.administered_date else "Not Given",
            _csv_safe(r.administered_by or "N/A"),
            _csv_safe(r.batch_number or "N/A"),
            _csv_safe(r.facility_name or "N/A")
        ])

    csv_data = output.getvalue()
    safe_name = re.sub(r"[^A-Za-z0-9_-]", "_", child.full_name).strip("_") or "child"
    filename = f"healthguard_vaccination_{safe_name}_{date.today().strftime('%Y%m%d')}.csv"

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

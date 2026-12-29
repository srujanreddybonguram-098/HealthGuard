from datetime import datetime, date
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError
from app.models import db, ChildProfile, AuditLog, Reminder
from app.services.vaccination_engine import (
    generate_child_vaccination_schedule,
    recalculate_child_vaccination_statuses,
    get_child_immunization_stats
)

child_bp = Blueprint("child", __name__, url_prefix="/child")

VALID_GENDERS = {"male", "female", "other"}
VALID_BLOOD_GROUPS = {"", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"}


def _parse_birth_weight(raw_value):
    if raw_value is None or str(raw_value).strip() == "":
        return None, None
    try:
        weight = float(raw_value)
    except ValueError:
        return None, "Birth weight must be a valid number (in kg)."
    if weight < 0.3 or weight > 10.0:
        return None, "Birth weight must be between 0.3 kg and 10.0 kg."
    return weight, None


@child_bp.route("/")
@login_required
def index():
    if current_user.has_role("health_worker", "admin"):
        children = ChildProfile.query.order_by(ChildProfile.created_at.desc()).all()
    else:
        children = ChildProfile.query.filter_by(guardian_user_id=current_user.id).all()

    child_cards = []
    for c in children:
        recalculate_child_vaccination_statuses(c.id)
        stats = get_child_immunization_stats(c.id)
        child_cards.append({
            "child": c,
            "stats": stats
        })

    return render_template("child/list.html", child_cards=child_cards)


@child_bp.route("/new", methods=["GET", "POST"])
@login_required
def new_child():
    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        dob_str = (request.form.get("date_of_birth") or "").strip()
        gender = (request.form.get("gender") or "male").strip().lower()
        birth_weight_raw = request.form.get("birth_weight_kg")
        birth_place = (request.form.get("birth_place") or "Government Hospital").strip()
        blood_group = (request.form.get("blood_group") or "").strip()
        rch_child_id = (request.form.get("rch_child_id") or "").strip()
        pediatrician = (request.form.get("pediatrician_or_anm") or "").strip()

        if not full_name or not dob_str:
            flash("Child's full name and Date of Birth are required.", "warning")
            return render_template("child/child_form.html")

        if gender not in VALID_GENDERS:
            flash("Please select a valid gender option.", "warning")
            return render_template("child/child_form.html")

        if blood_group not in VALID_BLOOD_GROUPS:
            flash("Please select a valid blood group.", "warning")
            return render_template("child/child_form.html")

        birth_weight, err = _parse_birth_weight(birth_weight_raw)
        if err:
            flash(err, "warning")
            return render_template("child/child_form.html")

        try:
            dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
        except ValueError:
            flash("Invalid date format for Date of Birth.", "danger")
            return render_template("child/child_form.html")

        today = date.today()
        if dob > today:
            flash("Date of Birth cannot be in the future.", "warning")
            return render_template("child/child_form.html")
        if dob.year < 1900:
            flash("Please enter a valid Date of Birth.", "warning")
            return render_template("child/child_form.html")

        mother_id = current_user.mother_profile.id if current_user.mother_profile else None

        try:
            child = ChildProfile(
                guardian_user_id=current_user.id,
                mother_id=mother_id,
                full_name=full_name[:100],
                date_of_birth=dob,
                gender=gender,
                birth_weight_kg=birth_weight,
                birth_place=birth_place[:100] or "Government Hospital",
                blood_group=blood_group or None,
                rch_child_id=rch_child_id[:32] or None,
                pediatrician_or_anm=pediatrician[:100] or None
            )
            db.session.add(child)
            db.session.flush()

            records = generate_child_vaccination_schedule(child, commit=False)
            db.session.flush()

            stats = get_child_immunization_stats(child.id)
            if stats["next_vaccine"]:
                nv = stats["next_vaccine"]
                rem = Reminder(
                    user_id=current_user.id,
                    child_id=child.id,
                    title=f"Upcoming Vaccination: {nv.vaccine.name}",
                    message=f"{child.full_name}'s {nv.vaccine.name} ({nv.vaccine.target_period}) is scheduled for {nv.due_date.strftime('%d %b %Y')}.",
                    reminder_type="vaccination",
                    due_date=nv.due_date
                )
                db.session.add(rem)

            log = AuditLog(
                user_id=current_user.id,
                action="REGISTER_CHILD",
                details=f"Registered child {child.full_name} (DOB: {dob}) with {len(records)} UIP vaccination schedules.",
                ip_address=request.remote_addr
            )
            db.session.add(log)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("A child profile with that RCH ID already exists. Please verify the RCH ID.", "danger")
            return render_template("child/child_form.html")

        flash(f"{child.full_name} has been registered! Personalized vaccination schedule has been generated.", "success")
        return redirect(url_for("vaccination.child_schedule", child_id=child.id))

    return render_template("child/child_form.html")


@child_bp.route("/<int:child_id>")
@login_required
def view_child(child_id: int):
    child = db.get_or_404(ChildProfile, child_id)
    if child.guardian_user_id != current_user.id and not current_user.has_role("health_worker", "admin"):
        abort(403)

    recalculate_child_vaccination_statuses(child.id)
    stats = get_child_immunization_stats(child.id)
    return render_template("child/view.html", child=child, stats=stats)


@child_bp.route("/<int:child_id>/edit", methods=["GET", "POST"])
@login_required
def edit_child(child_id: int):
    child = db.get_or_404(ChildProfile, child_id)
    if child.guardian_user_id != current_user.id and not current_user.has_role("health_worker", "admin"):
        abort(403)

    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        if not full_name:
            flash("Child's full name cannot be empty.", "warning")
            return render_template("child/child_form.html", child=child, is_edit=True)

        gender = (request.form.get("gender") or child.gender).strip().lower()
        if gender not in VALID_GENDERS:
            flash("Please select a valid gender option.", "warning")
            return render_template("child/child_form.html", child=child, is_edit=True)

        blood_group = (request.form.get("blood_group") or "").strip()
        if blood_group not in VALID_BLOOD_GROUPS:
            flash("Please select a valid blood group.", "warning")
            return render_template("child/child_form.html", child=child, is_edit=True)

        bw_raw = request.form.get("birth_weight_kg")
        birth_weight, err = _parse_birth_weight(bw_raw)
        if err:
            flash(err, "warning")
            return render_template("child/child_form.html", child=child, is_edit=True)

        child.full_name = full_name[:100]
        child.gender = gender
        if bw_raw is not None and str(bw_raw).strip() != "":
            child.birth_weight_kg = birth_weight
        child.birth_place = (request.form.get("birth_place") or child.birth_place or "").strip()[:100] or None
        child.blood_group = blood_group or None
        child.rch_child_id = (request.form.get("rch_child_id") or "").strip()[:32] or None
        child.pediatrician_or_anm = (request.form.get("pediatrician_or_anm") or "").strip()[:100] or None

        try:
            log = AuditLog(
                user_id=current_user.id,
                action="EDIT_CHILD",
                details=f"Updated child profile ID {child.id}",
                ip_address=request.remote_addr
            )
            db.session.add(log)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("A child profile with that RCH ID already exists. Please verify the RCH ID.", "danger")
            return render_template("child/child_form.html", child=child, is_edit=True)

        flash("Child information updated successfully.", "success")
        return redirect(url_for("child.view_child", child_id=child.id))

    return render_template("child/child_form.html", child=child, is_edit=True)

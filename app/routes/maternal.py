from datetime import datetime, date
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app.models import db, MotherProfile, Pregnancy, AntenatalCheckup, Reminder, AuditLog
from app.services.edd_calculator import calculate_edd, get_standard_anc_schedule, get_trimester_health_tips

maternal_bp = Blueprint("maternal", __name__, url_prefix="/maternal")

VALID_TT_DOSES = {"None", "TT-1", "TT-2", "TT-Booster"}
HIGH_RISK_ALERT_TAG = "[Alert: High risk flagged during ANC visit]"


def _parse_optional_float(raw_value, field_label, min_val, max_val):
    if raw_value is None or str(raw_value).strip() == "":
        return None, None
    try:
        val = float(raw_value)
    except ValueError:
        return None, f"{field_label} must be a valid number."
    if val < min_val or val > max_val:
        return None, f"{field_label} must be between {min_val} and {max_val}."
    return val, None


def _parse_optional_int(raw_value, field_label, min_val, max_val):
    if raw_value is None or str(raw_value).strip() == "":
        return None, None
    try:
        val = int(raw_value)
    except ValueError:
        return None, f"{field_label} must be a whole number."
    if val < min_val or val > max_val:
        return None, f"{field_label} must be between {min_val} and {max_val}."
    return val, None


@maternal_bp.route("/")
@login_required
def index():
    """Maternal health dashboard showing pregnancy tracking, EDD, and ANC visits."""
    if current_user.has_role("health_worker", "admin"):
        active_pregnancies = Pregnancy.query.filter_by(status="active").order_by(Pregnancy.estimated_delivery_date).all()
        registry_rows = []
        for preg in active_pregnancies:
            total_anc = preg.checkups.count()
            completed_anc = preg.checkups.filter(AntenatalCheckup.completed_date.isnot(None)).count()
            registry_rows.append({
                "pregnancy": preg,
                "completed_anc": completed_anc,
                "total_anc": total_anc
            })
        return render_template("maternal/health_worker_dashboard.html", registry_rows=registry_rows)

    # Mother / Guardian view
    mother_prof = current_user.mother_profile
    if not mother_prof:
        mother_prof = MotherProfile(user_id=current_user.id, state="Telangana")
        db.session.add(mother_prof)
        db.session.commit()

    active_pregnancy = Pregnancy.query.filter_by(mother_id=mother_prof.id, status="active").first()
    past_pregnancies = Pregnancy.query.filter_by(mother_id=mother_prof.id).filter(Pregnancy.status != "active").all()

    edd_data = None
    health_tips = []
    anc_checkups = []

    if active_pregnancy:
        edd_data = calculate_edd(active_pregnancy.last_menstrual_period)
        health_tips = get_trimester_health_tips(edd_data["trimester_num"])
        anc_checkups = active_pregnancy.checkups.order_by(AntenatalCheckup.checkup_number).all()

    maternal_reminders = Reminder.query.filter_by(
        user_id=current_user.id,
        reminder_type="anc_checkup",
        is_dismissed=False
    ).order_by(Reminder.due_date).all()

    return render_template(
        "maternal/dashboard.html",
        mother_profile=mother_prof,
        active_pregnancy=active_pregnancy,
        past_pregnancies=past_pregnancies,
        edd_data=edd_data,
        health_tips=health_tips,
        anc_checkups=anc_checkups,
        reminders=maternal_reminders
    )


@maternal_bp.route("/pregnancy/<int:pregnancy_id>")
@login_required
def view_pregnancy(pregnancy_id: int):
    """Detailed view of a specific pregnancy record (owner, health worker, or admin)."""
    pregnancy = db.get_or_404(Pregnancy, pregnancy_id)
    if pregnancy.mother.user_id != current_user.id and not current_user.has_role("health_worker", "admin"):
        abort(403)

    edd_data = calculate_edd(pregnancy.last_menstrual_period)
    health_tips = get_trimester_health_tips(edd_data["trimester_num"])
    anc_checkups = pregnancy.checkups.order_by(AntenatalCheckup.checkup_number).all()
    maternal_reminders = Reminder.query.filter_by(
        user_id=pregnancy.mother.user_id,
        reminder_type="anc_checkup",
        is_dismissed=False
    ).order_by(Reminder.due_date).all()

    return render_template(
        "maternal/dashboard.html",
        mother_profile=pregnancy.mother,
        active_pregnancy=pregnancy,
        past_pregnancies=[],
        edd_data=edd_data,
        health_tips=health_tips,
        anc_checkups=anc_checkups,
        reminders=maternal_reminders
    )


@maternal_bp.route("/pregnancy/new", methods=["GET", "POST"])
@login_required
def new_pregnancy():
    mother_prof = current_user.mother_profile
    if not mother_prof:
        mother_prof = MotherProfile(user_id=current_user.id)
        db.session.add(mother_prof)
        db.session.commit()

    if request.method == "POST":
        lmp_str = (request.form.get("last_menstrual_period") or "").strip()
        high_risk = (request.form.get("high_risk_factors") or "").strip()
        delivery_facility = (request.form.get("delivery_facility") or "").strip()
        notes = (request.form.get("notes") or "").strip()

        gravida, err = _parse_optional_int(request.form.get("gravida", 1), "Gravida", 1, 20)
        if err or gravida is None:
            flash(err or "Gravida must be at least 1.", "warning")
            return render_template("maternal/pregnancy_form.html")

        parity, err = _parse_optional_int(request.form.get("parity", 0), "Parity", 0, 20)
        if err or parity is None:
            flash(err or "Parity must be 0 or greater.", "warning")
            return render_template("maternal/pregnancy_form.html")

        if not lmp_str:
            flash("Please enter the date of your Last Menstrual Period (LMP).", "warning")
            return render_template("maternal/pregnancy_form.html")

        try:
            lmp_date = datetime.strptime(lmp_str, "%Y-%m-%d").date()
        except ValueError:
            flash("Invalid date format. Please use YYYY-MM-DD.", "danger")
            return render_template("maternal/pregnancy_form.html")

        today = date.today()
        if lmp_date > today:
            flash("LMP date cannot be in the future.", "warning")
            return render_template("maternal/pregnancy_form.html")

        if (today - lmp_date).days > 320:
            flash("LMP date is over 44 weeks ago. Please verify the date.", "warning")
            return render_template("maternal/pregnancy_form.html")

        edd_info = calculate_edd(lmp_date)
        edd_date = edd_info["estimated_delivery_date"]

        existing_active = Pregnancy.query.filter_by(mother_id=mother_prof.id, status="active").all()
        for p in existing_active:
            p.status = "delivered"

        pregnancy = Pregnancy(
            mother_id=mother_prof.id,
            last_menstrual_period=lmp_date,
            estimated_delivery_date=edd_date,
            gravida=gravida,
            parity=parity,
            status="active",
            high_risk_factors=high_risk or None,
            delivery_facility=delivery_facility[:150] or None,
            notes=notes or None
        )
        db.session.add(pregnancy)
        db.session.flush()

        standard_anc = get_standard_anc_schedule(lmp_date)
        for anc in standard_anc:
            checkup = AntenatalCheckup(
                pregnancy_id=pregnancy.id,
                checkup_number=anc["checkup_number"],
                scheduled_date=anc["due_date"],
                notes=anc["title"] + " - " + anc["key_activities"]
            )
            db.session.add(checkup)

        rem = Reminder(
            user_id=current_user.id,
            title="Upcoming 1st Antenatal Care (ANC) Visit",
            message=f"Please visit your nearest PHC/Anganwadi by {standard_anc[0]['due_date'].strftime('%d %b %Y')} for blood tests, TT injection, and MCP card registration.",
            reminder_type="anc_checkup",
            due_date=standard_anc[0]["due_date"]
        )
        db.session.add(rem)

        log = AuditLog(
            user_id=current_user.id,
            action="CREATE_PREGNANCY",
            details=f"Created pregnancy record with EDD {edd_date}",
            ip_address=request.remote_addr
        )
        db.session.add(log)
        db.session.commit()

        flash(f"Pregnancy registered successfully! Estimated Delivery Date: {edd_date.strftime('%d %B %Y')}.", "success")
        return redirect(url_for("maternal.index"))

    return render_template("maternal/pregnancy_form.html")


@maternal_bp.route("/pregnancy/<int:pregnancy_id>/checkup/<int:checkup_id>/record", methods=["GET", "POST"])
@login_required
def record_checkup(pregnancy_id: int, checkup_id: int):
    pregnancy = db.get_or_404(Pregnancy, pregnancy_id)
    checkup = db.get_or_404(AntenatalCheckup, checkup_id)

    # Verify the checkup actually belongs to the requested pregnancy (prevents IDOR)
    if checkup.pregnancy_id != pregnancy.id:
        abort(404)

    # Permission check: owner, health worker, or admin
    if pregnancy.mother.user_id != current_user.id and not current_user.has_role("health_worker", "admin"):
        abort(403)

    if request.method == "POST":
        completed_date_str = (request.form.get("completed_date") or "").strip()
        if not completed_date_str:
            completed_date = date.today()
        else:
            try:
                completed_date = datetime.strptime(completed_date_str, "%Y-%m-%d").date()
            except ValueError:
                flash("Invalid date format for visit date. Please use YYYY-MM-DD.", "danger")
                return render_template("maternal/checkup_form.html", pregnancy=pregnancy, checkup=checkup)

        if completed_date > date.today():
            flash("ANC checkup completion date cannot be in the future.", "warning")
            return render_template("maternal/checkup_form.html", pregnancy=pregnancy, checkup=checkup)

        if completed_date < pregnancy.last_menstrual_period:
            flash("ANC checkup date cannot be before the Last Menstrual Period (LMP).", "warning")
            return render_template("maternal/checkup_form.html", pregnancy=pregnancy, checkup=checkup)

        weight_kg, err = _parse_optional_float(request.form.get("weight_kg"), "Weight (kg)", 20.0, 250.0)
        if err:
            flash(err, "warning")
            return render_template("maternal/checkup_form.html", pregnancy=pregnancy, checkup=checkup)

        bp_systolic, err = _parse_optional_int(request.form.get("bp_systolic"), "Systolic BP", 50, 260)
        if err:
            flash(err, "warning")
            return render_template("maternal/checkup_form.html", pregnancy=pregnancy, checkup=checkup)

        bp_diastolic, err = _parse_optional_int(request.form.get("bp_diastolic"), "Diastolic BP", 30, 180)
        if err:
            flash(err, "warning")
            return render_template("maternal/checkup_form.html", pregnancy=pregnancy, checkup=checkup)

        hemoglobin, err = _parse_optional_float(request.form.get("hemoglobin_g_dl"), "Hemoglobin (g/dL)", 1.0, 25.0)
        if err:
            flash(err, "warning")
            return render_template("maternal/checkup_form.html", pregnancy=pregnancy, checkup=checkup)

        ifa_tablets, err = _parse_optional_int(request.form.get("iron_folic_acid_tablets"), "IFA tablets", 0, 500)
        if err:
            flash(err, "warning")
            return render_template("maternal/checkup_form.html", pregnancy=pregnancy, checkup=checkup)

        fhr, err = _parse_optional_int(request.form.get("fetal_heart_rate_bpm"), "Fetal heart rate (bpm)", 50, 240)
        if err:
            flash(err, "warning")
            return render_template("maternal/checkup_form.html", pregnancy=pregnancy, checkup=checkup)

        fundal_height, err = _parse_optional_float(request.form.get("fundal_height_cm"), "Fundal height (cm)", 0.0, 60.0)
        if err:
            flash(err, "warning")
            return render_template("maternal/checkup_form.html", pregnancy=pregnancy, checkup=checkup)

        tt_dose = (request.form.get("tetanus_toxoid_dose") or "None").strip()
        if tt_dose not in VALID_TT_DOSES:
            tt_dose = "None"

        checkup.completed_date = completed_date
        checkup.weight_kg = weight_kg
        checkup.bp_systolic = bp_systolic
        checkup.bp_diastolic = bp_diastolic
        checkup.hemoglobin_g_dl = hemoglobin
        checkup.tetanus_toxoid_dose = tt_dose
        checkup.iron_folic_acid_tablets = ifa_tablets or 0
        checkup.fetal_heart_rate_bpm = fhr
        checkup.fundal_height_cm = fundal_height
        checkup.conducted_by = (request.form.get("conducted_by") or "").strip()[:100] or None
        checkup.facility_name = (request.form.get("facility_name") or "").strip()[:150] or None
        checkup.notes = (request.form.get("notes") or "").strip() or None

        is_high_risk = (
            (checkup.hemoglobin_g_dl is not None and checkup.hemoglobin_g_dl < 7.0)
            or (checkup.bp_systolic is not None and checkup.bp_systolic >= 140)
            or (checkup.bp_diastolic is not None and checkup.bp_diastolic >= 90)
        )
        checkup.high_risk_flag = is_high_risk
        if is_high_risk:
            existing_factors = pregnancy.high_risk_factors or ""
            if HIGH_RISK_ALERT_TAG not in existing_factors:
                pregnancy.high_risk_factors = (existing_factors + " " + HIGH_RISK_ALERT_TAG).strip()
            flash("Notice: Clinical measurements indicate high-risk factors. Referral to Community Health Centre / District Hospital recommended.", "warning")

        log = AuditLog(
            user_id=current_user.id,
            action="RECORD_ANC_CHECKUP",
            details=f"Recorded ANC Checkup #{checkup.checkup_number} for pregnancy ID {pregnancy.id}",
            ip_address=request.remote_addr
        )
        db.session.add(log)
        db.session.commit()
        flash(f"ANC Checkup #{checkup.checkup_number} recorded successfully.", "success")
        return redirect(url_for("maternal.view_pregnancy", pregnancy_id=pregnancy.id))

    return render_template("maternal/checkup_form.html", pregnancy=pregnancy, checkup=checkup)

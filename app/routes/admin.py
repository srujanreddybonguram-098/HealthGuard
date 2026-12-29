from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from app.models import db, User, AuditLog, HealthcareFacility, VaccineReference

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

@admin_bp.before_request
@login_required
def require_admin():
    if not current_user.has_role("admin"):
        abort(403)

@admin_bp.route("/")
def index():
    users = User.query.order_by(User.created_at.desc()).limit(50).all()
    audit_logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(50).all()
    facilities = HealthcareFacility.query.order_by(HealthcareFacility.name).all()
    vaccine_catalog = VaccineReference.query.order_by(VaccineReference.recommended_age_days).all()

    return render_template(
        "admin/index.html",
        users=users,
        audit_logs=audit_logs,
        facilities=facilities,
        vaccine_catalog=vaccine_catalog
    )

@admin_bp.route("/user/<int:user_id>/role", methods=["POST"])
def change_user_role(user_id: int):
    user = db.get_or_404(User, user_id)
    if user.id == current_user.id:
        flash("You cannot change your own administrator role.", "warning")
        return redirect(url_for("admin.index"))

    new_role = (request.form.get("role") or "").strip()
    if new_role in ["mother_guardian", "health_worker", "admin"]:
        old_role = user.role
        user.role = new_role
        log = AuditLog(
            user_id=current_user.id,
            action="CHANGE_USER_ROLE",
            details=f"Changed user {user.username} role from {old_role} to {new_role}",
            ip_address=request.remote_addr
        )
        db.session.add(log)
        db.session.commit()
        flash(f"Updated role for {user.username} to {new_role}.", "success")
    else:
        flash("Invalid role specified.", "warning")

    return redirect(url_for("admin.index"))

@admin_bp.route("/facility/<int:facility_id>/toggle-verified", methods=["POST"])
def toggle_facility_verified(facility_id: int):
    fac = db.get_or_404(HealthcareFacility, facility_id)
    fac.is_verified = not fac.is_verified
    log = AuditLog(
        user_id=current_user.id,
        action="TOGGLE_FACILITY_VERIFIED",
        details=f"Set facility '{fac.name}' verified={fac.is_verified}",
        ip_address=request.remote_addr
    )
    db.session.add(log)
    db.session.commit()
    flash(f"Facility {fac.name} verification status updated.", "info")
    return redirect(url_for("admin.index"))

import re
from urllib.parse import urlparse
from email_validator import validate_email, EmailNotValidError
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy.exc import IntegrityError
from app.models import db, User, MotherProfile, AuditLog

auth_bp = Blueprint("auth", __name__)

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,64}$")
ALLOWED_BLOOD_GROUPS = {"", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"}


def _is_safe_next_url(target: str | None) -> bool:
    """Allow redirects only to local relative paths."""
    if not target:
        return False
    parsed = urlparse(target)
    return (
        parsed.scheme == ""
        and parsed.netloc == ""
        and target.startswith("/")
        and not target.startswith("//")
    )


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))

        # Look up by username or email (case-insensitive email)
        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier.lower())
        ).first()

        if user and user.check_password(password):
            if not user.is_active_user:
                flash("This account has been deactivated. Please contact support.", "danger")
                return render_template("auth/login.html")

            login_user(user, remember=remember)

            # Log action
            log = AuditLog(
                user_id=user.id,
                action="USER_LOGIN",
                details=f"Successful login from IP {request.remote_addr}",
                ip_address=request.remote_addr
            )
            db.session.add(log)
            db.session.commit()

            flash(f"Welcome back, {user.full_name}!", "success")
            next_page = request.args.get("next") or request.form.get("next")
            if _is_safe_next_url(next_page):
                return redirect(next_page)
            return redirect(url_for("main.index"))
        else:
            log = AuditLog(
                user_id=user.id if user else None,
                action="LOGIN_FAILED",
                details="Failed login attempt",
                ip_address=request.remote_addr
            )
            db.session.add(log)
            db.session.commit()
            flash("Invalid username/email or password. Please try again.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        email_raw = request.form.get("email", "").strip()
        phone_number = request.form.get("phone_number", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Public self-registration is strictly restricted to mother_guardian.
        # Health worker and administrator roles must be assigned by an admin.
        role = "mother_guardian"

        # Validation
        if not full_name or not username or not email_raw or not password:
            flash("Please fill in all required fields.", "warning")
            return render_template("auth/register.html")

        if len(full_name) > 100:
            flash("Full name must be 100 characters or fewer.", "warning")
            return render_template("auth/register.html")

        if not USERNAME_RE.match(username):
            flash("Username must be 3-64 characters using only letters, numbers, dots, hyphens, or underscores.", "warning")
            return render_template("auth/register.html")

        try:
            validated_email = validate_email(email_raw, check_deliverability=False)
            email = validated_email.normalized.lower()
        except EmailNotValidError:
            flash("Please enter a valid email address.", "warning")
            return render_template("auth/register.html")

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/register.html")

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "warning")
            return render_template("auth/register.html")

        if phone_number and not re.match(r"^[+\d][\d\s\-()]{5,19}$", phone_number):
            flash("Please enter a valid phone number.", "warning")
            return render_template("auth/register.html")

        # Check existing
        if User.query.filter_by(username=username).first():
            flash("Username already exists. Please choose a different one.", "danger")
            return render_template("auth/register.html")

        if User.query.filter_by(email=email).first():
            flash("An account with this email address already exists.", "danger")
            return render_template("auth/register.html")

        try:
            new_user = User(
                full_name=full_name,
                username=username,
                email=email,
                phone_number=phone_number or None,
                role=role
            )
            new_user.set_password(password)
            db.session.add(new_user)
            db.session.flush()

            village = request.form.get("village", "").strip()
            district = request.form.get("district", "Hyderabad").strip() or "Hyderabad"
            mother_prof = MotherProfile(
                user_id=new_user.id,
                village=village or None,
                district=district,
                state="Telangana"
            )
            db.session.add(mother_prof)

            log = AuditLog(
                user_id=new_user.id,
                action="USER_REGISTER",
                details=f"New user registered with role '{role}'",
                ip_address=request.remote_addr
            )
            db.session.add(log)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Username or email already exists. Please choose different credentials.", "danger")
            return render_template("auth/register.html")

        login_user(new_user)
        flash("Registration successful! Welcome to HealthGuard.", "success")
        return redirect(url_for("main.index"))

    return render_template("auth/register.html")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    log = AuditLog(
        user_id=current_user.id,
        action="USER_LOGOUT",
        details="User logged out",
        ip_address=request.remote_addr
    )
    db.session.add(log)
    db.session.commit()
    logout_user()
    flash("You have been safely logged out.", "info")
    return redirect(url_for("main.index"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    mother_prof = current_user.mother_profile

    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        if not full_name:
            flash("Full name cannot be empty.", "warning")
            return render_template("auth/profile.html", mother_profile=mother_prof)

        phone_number = (request.form.get("phone_number") or "").strip()
        if phone_number and not re.match(r"^[+\d][\d\s\-()]{5,19}$", phone_number):
            flash("Please enter a valid phone number.", "warning")
            return render_template("auth/profile.html", mother_profile=mother_prof)

        current_user.full_name = full_name[:100]
        current_user.phone_number = phone_number or None

        if mother_prof:
            village = (request.form.get("village") or "").strip()
            district = (request.form.get("district") or "").strip()
            blood_group = (request.form.get("blood_group") or "").strip()
            rch_id = (request.form.get("rch_id") or "").strip()
            em_name = (request.form.get("emergency_contact_name") or "").strip()
            em_phone = (request.form.get("emergency_contact_phone") or "").strip()

            if blood_group not in ALLOWED_BLOOD_GROUPS:
                flash("Please select a valid blood group.", "warning")
                return render_template("auth/profile.html", mother_profile=mother_prof)

            if em_phone and not re.match(r"^[+\d][\d\s\-()]{2,19}$", em_phone):
                flash("Please enter a valid emergency contact phone number.", "warning")
                return render_template("auth/profile.html", mother_profile=mother_prof)

            mother_prof.village = village[:100] or None
            mother_prof.district = district[:100] or mother_prof.district
            mother_prof.blood_group = blood_group or None
            # Store NULL when empty so unique constraint allows multiple unset RCH IDs
            mother_prof.rch_id = rch_id[:32] or None
            mother_prof.emergency_contact_name = em_name[:100] or None
            mother_prof.emergency_contact_phone = em_phone or None

        try:
            log = AuditLog(
                user_id=current_user.id,
                action="PROFILE_UPDATE",
                details="Updated user profile information",
                ip_address=request.remote_addr
            )
            db.session.add(log)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("That RCH ID is already registered to another profile. Please verify it.", "danger")
            return render_template("auth/profile.html", mother_profile=mother_prof)

        flash("Profile updated successfully.", "success")
        return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html", mother_profile=mother_prof)

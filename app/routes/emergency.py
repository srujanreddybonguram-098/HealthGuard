import re
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models import db, EmergencyContact, HealthcareFacility, AuditLog

emergency_bp = Blueprint("emergency", __name__, url_prefix="/emergency")

PHONE_RE = re.compile(r"^[+\d][\d\s\-()]{2,29}$")
ALLOWED_RELATIONSHIPS = {
    "ASHA Worker",
    "ANM Nurse",
    "Spouse",
    "Parent / Relative",
    "Local Doctor",
    "Neighbor",
    "Family Member",
}

@emergency_bp.route("/")
def index():
    """Emergency response hub with verified Indian emergency hotlines and personal contacts."""
    # Verified National Indian Emergency Contacts
    national_contacts = EmergencyContact.query.filter_by(is_national=True).all()
    
    # If not yet seeded in DB, fallback to structured list
    if not national_contacts:
        national_contacts = [
            {"name": "National Emergency Number", "phone_number": "112", "relationship_or_type": "Unified All-in-One Emergency", "description": "Unified emergency response for police, fire, and medical aid anywhere in India.", "is_toll_free": True},
            {"name": "Emergency Medical Response (Ambulance)", "phone_number": "108", "relationship_or_type": "Medical Dispatch", "description": "Toll-free 24/7 emergency ambulance with trained emergency medical technicians (EMTs).", "is_toll_free": True},
            {"name": "Janani Shishu Suraksha Karyakram (JSSK)", "phone_number": "102", "relationship_or_type": "Maternal & Newborn Ambulance", "description": "Free transport for pregnant mothers for institutional delivery and sick infants up to 1 year.", "is_toll_free": True},
            {"name": "Women in Distress Helpline", "phone_number": "181", "relationship_or_type": "Women Safety & Support", "description": "24/7 toll-free helpline providing immediate response to women facing distress or domestic emergencies.", "is_toll_free": True},
            {"name": "Childline India", "phone_number": "1098", "relationship_or_type": "Child Protection", "description": "24-hour, toll-free emergency phone outreach service for children in need of care and protection.", "is_toll_free": True},
            {"name": "National Health Helpline / Advice", "phone_number": "104", "relationship_or_type": "Medical & Health Advice", "description": "Health directory, preliminary medical advice, grievance redressal, and blood bank locator.", "is_toll_free": True},
            {"name": "Tele-MANAS", "phone_number": "14416", "relationship_or_type": "Mental Health & Psychological Aid", "description": "Government of India tele-mental health support service available in all regional languages.", "is_toll_free": True}
        ]

    # User's personal emergency contacts
    user_contacts = []
    if current_user.is_authenticated:
        user_contacts = EmergencyContact.query.filter_by(user_id=current_user.id).all()

    # Nearby 24/7 emergency facilities
    emergency_facilities = HealthcareFacility.query.filter_by(emergency_available=True).limit(6).all()

    return render_template(
        "emergency/index.html",
        national_contacts=national_contacts,
        user_contacts=user_contacts,
        emergency_facilities=emergency_facilities
    )

@emergency_bp.route("/contact/new", methods=["POST"])
@login_required
def add_contact():
    """Add a personal emergency contact (e.g. ASHA worker, local nurse, family member)."""
    name = (request.form.get("name") or "").strip()
    phone_number = (request.form.get("phone_number") or "").strip()
    relationship = (request.form.get("relationship") or "Family Member").strip()
    description = (request.form.get("description") or "").strip()

    if not name or not phone_number:
        flash("Contact Name and Phone Number are required.", "warning")
        return redirect(url_for("emergency.index"))

    if not PHONE_RE.match(phone_number):
        flash("Please enter a valid phone number (digits, +, -, spaces, or parentheses only).", "danger")
        return redirect(url_for("emergency.index"))

    if relationship not in ALLOWED_RELATIONSHIPS:
        relationship = "Family Member"

    contact = EmergencyContact(
        user_id=current_user.id,
        name=name[:120],
        phone_number=phone_number[:30],
        relationship_or_type=relationship,
        description=description or None,
        is_toll_free=False,
        is_national=False
    )
    db.session.add(contact)
    log = AuditLog(
        user_id=current_user.id,
        action="ADD_EMERGENCY_CONTACT",
        details=f"Added personal emergency contact ({relationship})",
        ip_address=request.remote_addr
    )
    db.session.add(log)
    db.session.commit()

    flash(f"Emergency contact '{contact.name}' added.", "success")
    return redirect(url_for("emergency.index"))

@emergency_bp.route("/contact/<int:contact_id>/delete", methods=["POST"])
@login_required
def delete_contact(contact_id: int):
    contact = db.get_or_404(EmergencyContact, contact_id)
    if contact.is_national:
        flash("National emergency numbers cannot be deleted.", "danger")
        return redirect(url_for("emergency.index"))
    if contact.user_id != current_user.id and not current_user.has_role("admin"):
        flash("Unauthorized action.", "danger")
        return redirect(url_for("emergency.index"))

    db.session.delete(contact)
    log = AuditLog(
        user_id=current_user.id,
        action="DELETE_EMERGENCY_CONTACT",
        details=f"Removed personal emergency contact ID {contact_id}",
        ip_address=request.remote_addr
    )
    db.session.add(log)
    db.session.commit()
    flash("Emergency contact removed.", "info")
    return redirect(url_for("emergency.index"))

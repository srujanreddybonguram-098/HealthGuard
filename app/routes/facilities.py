from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models import db, HealthcareFacility, AuditLog
from app.services.geo_service import find_nearby_facilities

facilities_bp = Blueprint("facilities", __name__, url_prefix="/facilities")

VALID_FACILITY_TYPES = {"phc", "chc", "hospital", "clinic", "pharmacy", "emergency"}
VALID_FILTER_TYPES = {"all"} | VALID_FACILITY_TYPES


def _parse_coordinates(lat_str, lng_str):
    """Validate optional latitude/longitude pair."""
    if not lat_str and not lng_str:
        return None, None, None
    if not lat_str or not lng_str:
        return None, None, "Both latitude and longitude must be provided together."
    try:
        lat = float(lat_str)
        lng = float(lng_str)
    except ValueError:
        return None, None, "Latitude and longitude must be valid decimal numbers."
    if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lng <= 180.0):
        return None, None, "Coordinates out of range (lat: -90 to 90, lng: -180 to 180)."
    return lat, lng, None


@facilities_bp.route("/")
def index():
    """Interactive Leaflet map and healthcare facility locator."""
    search_q = request.args.get("q", "").strip()
    fac_type = request.args.get("type", "all").strip().lower()
    if fac_type not in VALID_FILTER_TYPES:
        fac_type = "all"

    initial_facilities = find_nearby_facilities(
        user_lat=17.3850,
        user_lng=78.4867,
        facility_type=fac_type if fac_type != "all" else None,
        search_query=search_q if search_q else None,
        max_radius_km=100.0
    )

    return render_template(
        "facilities/index.html",
        facilities=initial_facilities,
        search_q=search_q,
        fac_type=fac_type
    )


@facilities_bp.route("/api/list")
def api_facilities_list():
    """AJAX JSON endpoint for Leaflet map markers and real-time distance calculation."""
    lat_str = (request.args.get("lat") or "").strip()
    lng_str = (request.args.get("lng") or "").strip()
    fac_type = (request.args.get("type") or "all").strip().lower()
    search_q = (request.args.get("q") or "").strip()

    if fac_type not in VALID_FILTER_TYPES:
        fac_type = "all"

    user_lat, user_lng, coord_err = _parse_coordinates(lat_str, lng_str)
    if coord_err:
        return jsonify({"success": False, "error": coord_err, "count": 0, "facilities": []}), 400

    facilities = find_nearby_facilities(
        user_lat=user_lat,
        user_lng=user_lng,
        facility_type=fac_type if fac_type != "all" else None,
        search_query=search_q if search_q else None,
        max_radius_km=150.0
    )

    return jsonify({
        "success": True,
        "count": len(facilities),
        "facilities": facilities
    })


@facilities_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_facility():
    """Health worker & Admin feature to register a new verified rural healthcare facility."""
    if not current_user.has_role("health_worker", "admin"):
        flash("Only authorized health personnel can register healthcare facilities.", "danger")
        return redirect(url_for("facilities.index"))

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        facility_type = (request.form.get("facility_type") or "phc").strip().lower()
        address = (request.form.get("address") or "").strip()
        district = (request.form.get("district") or "Hyderabad").strip()
        state = (request.form.get("state") or "Telangana").strip()
        pincode = (request.form.get("pincode") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        lat_str = (request.form.get("latitude") or "").strip()
        lng_str = (request.form.get("longitude") or "").strip()
        emergency = bool(request.form.get("emergency_available"))
        maternal = bool(request.form.get("maternal_care_available"))
        vaccine = bool(request.form.get("vaccination_available"))
        operating_hours = (request.form.get("operating_hours") or "9:00 AM - 5:00 PM").strip() or "9:00 AM - 5:00 PM"
        services = (request.form.get("services_offered") or "").strip()

        if facility_type not in VALID_FACILITY_TYPES:
            facility_type = "phc"

        if not name or not address or not lat_str or not lng_str:
            flash("Facility Name, Address, and Coordinates (Latitude & Longitude) are required.", "warning")
            return render_template("facilities/facility_form.html")

        latitude, longitude, coord_err = _parse_coordinates(lat_str, lng_str)
        if coord_err:
            flash(coord_err, "danger")
            return render_template("facilities/facility_form.html")

        fac = HealthcareFacility(
            name=name[:150],
            facility_type=facility_type,
            address=address[:255],
            district=district[:100],
            state=state[:100],
            pincode=pincode[:10] or None,
            phone=phone[:30] or None,
            emergency_available=emergency,
            maternal_care_available=maternal,
            vaccination_available=vaccine,
            latitude=latitude,
            longitude=longitude,
            operating_hours=operating_hours[:100],
            services_offered=services or None,
            # Facilities submitted by admins are immediately verified; workers' can be reviewed by admin
            is_verified=current_user.has_role("admin")
        )
        db.session.add(fac)

        log = AuditLog(
            user_id=current_user.id,
            action="ADD_FACILITY",
            details=f"Registered facility {fac.name} ({facility_type}) verified={fac.is_verified}",
            ip_address=request.remote_addr
        )
        db.session.add(log)
        db.session.commit()

        if fac.is_verified:
            flash(f"Facility '{fac.name}' has been added and verified successfully.", "success")
        else:
            flash(f"Facility '{fac.name}' has been submitted and is pending administrator verification.", "info")
        return redirect(url_for("facilities.index"))

    return render_template("facilities/facility_form.html")

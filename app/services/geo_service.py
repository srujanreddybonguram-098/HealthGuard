import math
from typing import List, Dict, Any, Optional
from app.models.facility import HealthcareFacility

def calculate_haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points on Earth
    using the Haversine formula (returns distance in kilometers).
    """
    earth_radius_km = 6371.0

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (math.sin(delta_phi / 2.0) ** 2 +
         math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2)
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

    return earth_radius_km * c

def find_nearby_facilities(
    user_lat: Optional[float] = None,
    user_lng: Optional[float] = None,
    facility_type: Optional[str] = None,
    search_query: Optional[str] = None,
    max_radius_km: float = 50.0
) -> List[Dict[str, Any]]:
    """
    Query database for healthcare facilities with optional distance sorting and type filter.
    """
    query = HealthcareFacility.query.filter_by(is_verified=True)

    if facility_type and facility_type != "all":
        if facility_type == "emergency":
            query = query.filter_by(emergency_available=True)
        else:
            query = query.filter_by(facility_type=facility_type)

    if search_query:
        search_pattern = f"%{search_query.strip()}%"
        query = query.filter(
            (HealthcareFacility.name.ilike(search_pattern)) |
            (HealthcareFacility.district.ilike(search_pattern)) |
            (HealthcareFacility.address.ilike(search_pattern))
        )

    facilities = query.all()
    results = []

    for fac in facilities:
        data = fac.to_dict(user_lat=user_lat, user_lng=user_lng)
        if user_lat is not None and user_lng is not None:
            dist = calculate_haversine_distance(user_lat, user_lng, fac.latitude, fac.longitude)
            data["distance_km"] = round(dist, 2)
            if dist <= max_radius_km:
                results.append(data)
        else:
            data["distance_km"] = None
            results.append(data)

    if user_lat is not None and user_lng is not None:
        results.sort(key=lambda x: x["distance_km"])

    return results

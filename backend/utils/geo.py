import math
import httpx


# ─── Haversine ────────────────────────────────────────────────────────────────

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371
    dLat = math.radians(lat2 - lat1)
    dLon = math.radians(lon2 - lon1)
    a = (math.sin(dLat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dLon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# ─── Nearest Ambulance ────────────────────────────────────────────────────────

async def find_nearest_ambulance(db, patient_lat: float, patient_lng: float) -> dict | None:
    min_dist = float("inf")
    nearest = None
    async for amb in db.ambulances.find({"available": True}):
        dist = haversine(patient_lat, patient_lng, amb["lat"], amb["lng"])
        if dist < min_dist:
            min_dist = dist
            nearest = amb
    if nearest:
        nearest["id"] = str(nearest.pop("_id"))
        nearest["distance_km"] = round(min_dist, 2)
    return nearest


# ─── Smart Hospital Assignment ────────────────────────────────────────────────

async def find_best_hospital(
    db,
    patient_lat: float,
    patient_lng: float,
    required_facilities: list[str] = None,
) -> dict | None:
    """
    AI hospital assignment:
    1. Find all hospitals sorted by distance (Haversine)
    2. Filter: has ALL required_facilities AND beds_available > 0
    3. Return nearest matching hospital
    Fallback: nearest hospital regardless of facilities
    """
    required_facilities = [f.lower() for f in (required_facilities or [])]

    hospitals = []
    async for h in db.hospitals.find():
        dist = haversine(patient_lat, patient_lng, h["lat"], h["lng"])
        h["_dist"] = dist
        h["id"] = str(h.pop("_id"))
        hospitals.append(h)

    hospitals.sort(key=lambda h: h["_dist"])

    # Try to find hospital with all required facilities AND available beds
    if required_facilities:
        for h in hospitals:
            h_facs = [f.lower() for f in h.get("facilities", [])]
            beds_ok = h.get("beds_available", 1) > 0
            facs_ok = all(rf in h_facs or any(rf in hf for hf in h_facs) for rf in required_facilities)
            if beds_ok and facs_ok:
                h["distance_km"] = round(h["_dist"], 2)
                h["match_reason"] = "facilities_match"
                return h

    # Fallback: nearest with available beds
    for h in hospitals:
        if h.get("beds_available", 1) > 0:
            h["distance_km"] = round(h["_dist"], 2)
            h["match_reason"] = "nearest_available"
            return h

    # Last resort: nearest
    if hospitals:
        hospitals[0]["distance_km"] = round(hospitals[0]["_dist"], 2)
        hospitals[0]["match_reason"] = "nearest_fallback"
        return hospitals[0]

    return None


# ─── OSRM Routing ─────────────────────────────────────────────────────────────

async def get_osrm_route(
    start_lat: float, start_lng: float,
    end_lat: float, end_lng: float,
) -> list[list[float]]:
    url = (
        f"https://router.project-osrm.org/route/v1/driving/"
        f"{start_lng},{start_lat};{end_lng},{end_lat}"
        f"?overview=full&geometries=geojson"
    )
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url)
            data = resp.json()
        if data.get("code") == "Ok":
            coords = data["routes"][0]["geometry"]["coordinates"]
            duration_s = data["routes"][0].get("duration", 0)
            distance_m = data["routes"][0].get("distance", 0)
            return {
                "polyline": [[c[1], c[0]] for c in coords],
                "duration_min": round(duration_s / 60, 1),
                "distance_km": round(distance_m / 1000, 2),
            }
    except Exception:
        pass
    return {"polyline": [[start_lat, start_lng], [end_lat, end_lng]], "duration_min": None, "distance_km": None}


async def get_full_route(
    amb_lat: float, amb_lng: float,
    patient_lat: float, patient_lng: float,
    hospital_lat: float, hospital_lng: float,
) -> list[list[float]]:
    """Full route: ambulance → patient → hospital. Returns combined polyline."""
    seg1 = await get_osrm_route(amb_lat, amb_lng, patient_lat, patient_lng)
    seg2 = await get_osrm_route(patient_lat, patient_lng, hospital_lat, hospital_lng)
    combined = seg1["polyline"] + seg2["polyline"]
    total_min = (seg1["duration_min"] or 0) + (seg2["duration_min"] or 0)
    total_km = (seg1["distance_km"] or 0) + (seg2["distance_km"] or 0)
    return combined


async def get_route_with_eta(
    start_lat: float, start_lng: float,
    end_lat: float, end_lng: float,
) -> dict:
    """Returns polyline + ETA for a single segment."""
    return await get_osrm_route(start_lat, start_lng, end_lat, end_lng)

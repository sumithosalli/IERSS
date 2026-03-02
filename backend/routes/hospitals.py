"""
Hospital routes — hospitals list, facility management (beds/doctors/status),
hospital-records (patient queue), route-to-hospital for ambulance.
Supports lookup by both MongoDB ObjectId AND hospital_id string (e.g. "HOSP001").
"""
from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId
from database import get_db
from auth.dependencies import require_role
from utils.geo import get_route_with_eta

router = APIRouter(prefix="/api", tags=["hospitals"])


def serialize(doc) -> dict:
    doc["id"] = str(doc.pop("_id"))
    if "created_at" in doc:
        doc["created_at"] = (
            doc["created_at"].isoformat()
            if hasattr(doc["created_at"], "isoformat")
            else doc["created_at"]
        )
    return doc


async def _find_hospital(db, hospital_id: str):
    """
    Lookup hospital by either:
    - MongoDB ObjectId (24-char hex), OR
    - hospital_id string field (e.g. "HOSP001")
    Returns the raw document or None.
    """
    # Try string hospital_id first (matches seed data pattern)
    doc = await db.hospitals.find_one({"hospital_id": hospital_id})
    if doc:
        return doc
    # Fallback: try ObjectId
    try:
        doc = await db.hospitals.find_one({"_id": ObjectId(hospital_id)})
    except Exception:
        pass
    return doc


# ── Hospital List & Details ────────────────────────────────────────────────────

@router.get("/hospitals")
async def list_hospitals(db=Depends(get_db)):
    hospitals = []
    async for doc in db.hospitals.find():
        hospitals.append(serialize(doc))
    return hospitals


@router.get("/hospitals/nearby")
async def nearby_hospitals(db=Depends(get_db)):
    hospitals = []
    async for doc in db.hospitals.find():
        hospitals.append(serialize(doc))
    return hospitals


@router.get("/hospitals/{hospital_id}/facilities")
async def get_hospital_facilities(hospital_id: str, db=Depends(get_db)):
    doc = await _find_hospital(db, hospital_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Hospital not found")
    return serialize(doc)


# ── Facility Management (hospital staff only) ──────────────────────────────────

@router.patch("/hospitals/{hospital_id}/beds")
async def update_beds(
    hospital_id: str,
    body: dict,
    db=Depends(get_db),
    current_user=Depends(require_role("hospital")),
):
    """Hospital staff update: beds_available, icu_available, ventilators."""
    doc = await _find_hospital(db, hospital_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Hospital not found")
    oid = doc["_id"]

    update = {}
    if "beds_available" in body:
        update["beds_available"] = max(0, int(body["beds_available"]))
    if "icu_available" in body:
        update["icu_available"] = max(0, int(body["icu_available"]))
    if "ventilators" in body:
        update["ventilators"] = max(0, int(body["ventilators"]))
    if not update:
        raise HTTPException(status_code=400, detail="Nothing to update")

    # Auto-recompute status from bed occupancy
    new_beds = update.get("beds_available", doc.get("beds_available", 0))
    total    = doc.get("beds_total", 50)
    if new_beds == 0:
        update["status"] = "full"
    elif new_beds / max(total, 1) < 0.2:
        update["status"] = "near_capacity"
    else:
        update["status"] = "available"

    await db.hospitals.update_one({"_id": oid}, {"$set": update})
    updated = await db.hospitals.find_one({"_id": oid})
    return serialize(updated)


@router.patch("/hospitals/{hospital_id}/doctors")
async def update_doctors(
    hospital_id: str,
    body: dict,
    db=Depends(get_db),
    current_user=Depends(require_role("hospital")),
):
    """
    Update doctor availability by specialty.
    Body: {specialty: {"available": int}} OR {specialty: int} (legacy).
    """
    doc = await _find_hospital(db, hospital_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Hospital not found")
    oid = doc["_id"]

    current_doctors = doc.get("doctors", {})
    for spec, val in body.items():
        if isinstance(val, dict):
            # Merge —  preserve total, update available
            existing = current_doctors.get(spec, {})
            if isinstance(existing, dict):
                existing["available"] = max(0, int(val.get("available", 0)))
                current_doctors[spec] = existing
            else:
                current_doctors[spec] = {"total": int(existing), "available": max(0, int(val.get("available", 0)))}
        else:
            # Legacy int — store as int
            current_doctors[spec] = max(0, int(val))

    await db.hospitals.update_one({"_id": oid}, {"$set": {"doctors": current_doctors}})
    updated = await db.hospitals.find_one({"_id": oid})
    return serialize(updated)


# ── Route to Hospital (for ambulance navigation) ──────────────────────────────

@router.get("/hospitals/{hospital_id}/route")
async def route_to_hospital(
    hospital_id: str,
    amb_lat: float,
    amb_lng: float,
    db=Depends(get_db),
):
    """Get OSRM road route + ETA from ambulance position to hospital."""
    hospital = await _find_hospital(db, hospital_id)
    if not hospital:
        raise HTTPException(status_code=404, detail="Hospital not found")
    route = await get_route_with_eta(amb_lat, amb_lng, hospital["lat"], hospital["lng"])
    return {
        "hospital_name": hospital["name"],
        "hospital_lat":  hospital["lat"],
        "hospital_lng":  hospital["lng"],
        **route,
    }


# ── Hospital Records (patient intake queue for hospital dashboard) ─────────────

@router.get("/hospital-records")
async def list_hospital_records(hospital_id: str = None, db=Depends(get_db)):
    """
    Return hospital records.
    - If hospital_id is supplied, only return records assigned to that hospital.
    - Otherwise return all (for admin / debugging).
    """
    query = {}
    if hospital_id:
        # Match by assigned_hospital.hospital_id OR assigned_hospital.name
        query = {
            "$or": [
                {"assigned_hospital.hospital_id": hospital_id},
                {"assigned_hospital.name": hospital_id},
                {"hospital_id": hospital_id},
            ]
        }
    records = []
    async for doc in db.hospital_records.find(query).sort("risk", -1):
        records.append(serialize(doc))
    return records


@router.get("/hospital-alerts")
async def list_hospital_alerts(hospital_id: str = None, db=Depends(get_db)):
    """
    Return hospital_sos alerts scoped to a specific hospital for the
    Risk Analysis / alert tabs on the hospital dashboard.
    """
    query = {}
    if hospital_id:
        query = {
            "$or": [
                {"assigned_hospital.hospital_id": hospital_id},
                {"assigned_hospital.name": hospital_id},
            ]
        }
    alerts = []
    async for doc in db.hospital_sos.find(query).sort("created_at", -1).limit(100):
        doc["id"] = str(doc.pop("_id"))
        if "created_at" in doc:
            doc["created_at"] = (
                doc["created_at"].isoformat()
                if hasattr(doc["created_at"], "isoformat")
                else doc["created_at"]
            )
        alerts.append(doc)
    return alerts


@router.patch("/hospital-records/{record_id}/accept")
async def accept_record(record_id: str, db=Depends(get_db)):
    try:
        oid = ObjectId(record_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid record ID")
    await db.hospital_records.update_one({"_id": oid}, {"$set": {"status": "accepted"}})
    doc = await db.hospital_records.find_one({"_id": oid})
    return serialize(doc)


@router.patch("/hospital-records/{record_id}/refer")
async def refer_record(record_id: str, db=Depends(get_db)):
    try:
        oid = ObjectId(record_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid record ID")
    await db.hospital_records.update_one({"_id": oid}, {"$set": {"status": "referred"}})
    doc = await db.hospital_records.find_one({"_id": oid})
    return serialize(doc)


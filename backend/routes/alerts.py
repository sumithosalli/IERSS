from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId
from database import get_db
from models.alert import EmergencyAlertCreate, HospitalSOSCreate
from utils.geo import find_nearest_ambulance, find_best_hospital, get_full_route, get_route_with_eta
from datetime import datetime

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


def serialize_alert(doc) -> dict:
    doc["id"] = str(doc.pop("_id", doc.get("id", "")))
    if "created_at" in doc:
        doc["created_at"] = doc["created_at"].isoformat()
    return doc


@router.get("")
async def list_alerts(db=Depends(get_db)):
    alerts = []
    async for doc in db.alerts.find().sort("risk", -1):
        alerts.append(serialize_alert(doc))
    return alerts


@router.post("")
async def create_alert(alert: EmergencyAlertCreate, db=Depends(get_db)):
    data = alert.dict()
    data["created_at"] = datetime.utcnow()
    data.setdefault("time", "just now")
    result = await db.alerts.insert_one(data)
    data["id"] = str(result.inserted_id)
    return data


@router.patch("/{alert_id}/dispatch")
async def dispatch_alert(alert_id: str, db=Depends(get_db)):
    try:
        oid = ObjectId(alert_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid alert ID")
    result = await db.alerts.update_one({"_id": oid}, {"$set": {"status": "dispatched"}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Alert not found")
    doc = await db.alerts.find_one({"_id": oid})
    return serialize_alert(doc)


@router.patch("/sos/{alert_id}/status")
async def update_sos_status(alert_id: str, body: dict, db=Depends(get_db)):
    """Update ambulance status:
    dispatched → en_route (Coming) → going_to_hospital → at_hospital
    """
    VALID = {"dispatched", "en_route", "going_to_hospital", "at_hospital", "completed"}
    STATUS_LABELS = {
        "dispatched":        "Dispatched",
        "en_route":          "En-Route to Patient",
        "going_to_hospital": "Going to Hospital",
        "at_hospital":       "At Hospital",
        "completed":         "Completed",
    }
    new_status = body.get("status", "")
    if new_status not in VALID:
        raise HTTPException(status_code=400, detail=f"Invalid status. Use: {VALID}")
    try:
        oid = ObjectId(alert_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid alert ID")

    await db.hospital_sos.update_one(
        {"_id": oid},
        {"$set": {"status": new_status, "updated_at": datetime.utcnow()}}
    )
    # Mirror status in hospital records for hospital dashboard
    await db.hospital_records.update_many(
        {"alert_id": alert_id},
        {"$set": {"ambulanceStatus": STATUS_LABELS.get(new_status, new_status)}}
    )
    # Free ambulance when arriving at hospital
    if new_status in ("at_hospital", "completed"):
        alert = await db.hospital_sos.find_one({"_id": oid})
        if alert and alert.get("assigned_ambulance"):
            vid = alert["assigned_ambulance"]["vehicle_id"]
            await db.ambulances.update_one(
                {"vehicle_id": vid},
                {"$set": {"available": True, "assigned_alert_id": None}}
            )
    return {"status": new_status, "alert_id": alert_id, "label": STATUS_LABELS.get(new_status)}



@router.post("/hospital-sos")
async def hospital_sos(sos: HospitalSOSCreate, db=Depends(get_db)):
    """Full Uber-like + smart hospital dispatch."""
    patient_lat = sos.lat or 12.9716
    patient_lng = sos.lng or 77.5946
    required_facs = getattr(sos, "required_facilities", None) or []

    nearest_amb = await find_nearest_ambulance(db, patient_lat, patient_lng)
    best_hospital = await find_best_hospital(db, patient_lat, patient_lng, required_facs)

    route_polyline = []
    if nearest_amb and best_hospital:
        route_polyline = await get_full_route(
            nearest_amb["lat"], nearest_amb["lng"],
            patient_lat, patient_lng,
            best_hospital["lat"], best_hospital["lng"],
        )

    alert_data = {
        "type": "hospital_sos",
        "user_location": sos.user_location or "Unknown",
        "lat": patient_lat,
        "lng": patient_lng,
        "message": sos.message if hasattr(sos, "message") else "",
        "status": "dispatched" if nearest_amb else "pending",
        "assigned_ambulance": nearest_amb,
        "assigned_hospital": best_hospital,
        "route_polyline": route_polyline,
        "created_at": datetime.utcnow(),
    }

    result = await db.hospital_sos.insert_one(alert_data)
    alert_id = str(result.inserted_id)

    if nearest_amb:
        await db.ambulances.update_one(
            {"vehicle_id": nearest_amb["vehicle_id"]},
            {"$set": {"available": False, "assigned_alert_id": alert_id}}
        )
        # Push to ambulance WebSocket
        from routes.websocket import ambulance_connections
        vid = nearest_amb["vehicle_id"]
        if vid in ambulance_connections:
            try:
                await ambulance_connections[vid].send_json({
                    "type": "new_assignment",
                    "alert_id": alert_id,
                    "patient_lat": patient_lat,
                    "patient_lng": patient_lng,
                    "patient_location": sos.user_location,
                    "route_polyline": route_polyline,
                    "hospital": best_hospital,
                })
            except Exception:
                pass

    return {
        "alert_id": alert_id,
        "message": "SOS sent — ambulance dispatched" if nearest_amb else "SOS sent — no ambulances available",
        "assigned_ambulance": nearest_amb,
        "assigned_hospital": best_hospital,
        "route_polyline": route_polyline,
        "match_reason": best_hospital.get("match_reason") if best_hospital else None,
    }


@router.get("/sos/{alert_id}")
async def get_sos_alert(alert_id: str, db=Depends(get_db)):
    try:
        doc = await db.hospital_sos.find_one({"_id": ObjectId(alert_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid alert ID")
    if not doc:
        raise HTTPException(status_code=404, detail="Alert not found")
    doc["id"] = str(doc.pop("_id"))
    if "created_at" in doc:
        doc["created_at"] = doc["created_at"].isoformat()
    return doc

"""
Adds to existing ambulances collection:
- `available` fleet for dispatch
- `ambulance_drivers` collection (with hashed passwords)
- `hospital_accounts` collection (with hashed passwords)
"""
from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId
from database import get_db
from auth.dependencies import require_role, get_current_user

router = APIRouter(prefix="/api", tags=["ambulances"])


def serialize(doc) -> dict:
    doc["id"] = str(doc["_id"])
    doc.pop("_id", None)
    return doc


@router.get("/ambulances")
async def list_ambulances(db=Depends(get_db)):
    """List all ambulances with availability status."""
    ambs = []
    async for doc in db.ambulances.find():
        ambs.append(serialize(doc))
    return ambs


@router.patch("/ambulances/{vehicle_id}/available")
async def set_available(
    vehicle_id: str,
    db=Depends(get_db),
    current_user=Depends(get_current_user),   # any authenticated user
):
    """Ambulance driver marks themselves as available again after completing a job."""
    await db.ambulances.update_one(
        {"vehicle_id": vehicle_id},
        {"$set": {"available": True, "assigned_alert_id": None}}
    )
    return {"message": f"{vehicle_id} marked as available"}


@router.get("/ambulances/assignments")
async def get_my_assignments(
    db=Depends(get_db),
    current_user=Depends(get_current_user),   # any valid JWT — ambulance, hospital, etc.
):
    """Get the current assignment for the logged-in ambulance driver.
    vehicle_id is extracted from the JWT so each driver only sees their own assignment.
    """
    vehicle_id = current_user.get("vehicle_id", "")
    amb = await db.ambulances.find_one({"vehicle_id": vehicle_id})
    if not amb or not amb.get("assigned_alert_id"):
        return {"assignment": None}

    try:
        alert = await db.hospital_sos.find_one({"_id": ObjectId(amb["assigned_alert_id"])})
    except Exception:
        return {"assignment": None}

    if alert:
        alert["id"] = str(alert.pop("_id"))
        if "created_at" in alert:
            alert["created_at"] = alert["created_at"].isoformat()
    return {"assignment": alert, "vehicle_id": vehicle_id}

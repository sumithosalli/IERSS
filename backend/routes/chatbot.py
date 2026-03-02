"""
Chatbot routes: create session, send message, get session.
"""
from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId
from datetime import datetime
from database import get_db
from models.chatbot import (
    ChatSessionCreate, ChatSessionResponse,
    ChatMessageRequest, ChatMessageResponse,
)
from agents.chatbot_agent import get_opening_message, get_ai_response
from utils.geo import find_nearest_ambulance, find_best_hospital, get_full_route
from routes.websocket import ambulance_connections

router = APIRouter(prefix="/api/chatbot", tags=["chatbot"])


def _now():
    return datetime.utcnow()


@router.post("/session", response_model=ChatSessionResponse)
async def create_session(body: ChatSessionCreate, db=Depends(get_db)):
    """Start a new AI chatbot intake session."""
    opening = get_opening_message(gps_address=body.gps_address)

    session_doc = {
        "stage": opening["stage"],
        "messages": [{"role": "ai", "content": opening["ai_message"], "timestamp": _now()}],
        "collected_data": {
            "gps_lat": body.gps_lat,
            "gps_lng": body.gps_lng,
            "gps_address": body.gps_address,
            "address": body.gps_address,   # pre-fill address with GPS if available
        },
        "is_complete": False,
        "risk_result": None,
        "dispatch_result": None,
        "created_at": _now(),
    }
    result = await db.chatbot_sessions.insert_one(session_doc)
    return ChatSessionResponse(
        session_id=str(result.inserted_id),
        ai_message=opening["ai_message"],
        stage=opening["stage"],
    )


@router.post("/message", response_model=ChatMessageResponse)
async def send_message(body: ChatMessageRequest, db=Depends(get_db)):
    """Send user answer, receive AI next question or final risk result."""
    try:
        session = await db.chatbot_sessions.find_one({"_id": ObjectId(body.session_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid session ID")
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.get("is_complete"):
        raise HTTPException(status_code=400, detail="Session already complete")

    current_stage = session["stage"]
    collected = session.get("collected_data", {})

    # User message
    user_msg = {"role": "user", "content": body.user_message, "timestamp": _now()}

    # Get AI response
    result = await get_ai_response(current_stage, body.user_message, collected)
    ai_msg = {"role": "ai", "content": result["ai_message"], "timestamp": _now()}

    dispatch_result = None

    # If intake complete → dispatch
    if result["is_complete"]:
        risk = result["risk_result"]
        updated = result["updated_collected"]

        lat = updated.get("gps_lat") or 12.9716
        lng = updated.get("gps_lng") or 77.5946
        required_facs = risk.get("required_facilities", ["General Ward"])

        # Find nearest ambulance + best hospital
        nearest_amb = await find_nearest_ambulance(db, lat, lng)
        best_hospital = await find_best_hospital(db, lat, lng, required_facs)

        route_polyline = []
        if nearest_amb and best_hospital:
            route_polyline = await get_full_route(
                nearest_amb["lat"], nearest_amb["lng"],
                lat, lng,
                best_hospital["lat"], best_hospital["lng"],
            )

        # Save hospital record
        alert_id = None
        if nearest_amb:
            alert_doc = {
                "type": "chatbot_sos",
                "patient_intake": updated,
                "risk_result": risk,
                "lat": lat,
                "lng": lng,
                "user_location": updated.get("gps_address") or updated.get("address", "Unknown"),
                "status": "dispatched",
                "assigned_ambulance": nearest_amb,
                "assigned_hospital": best_hospital,
                "route_polyline": route_polyline,
                "created_at": _now(),
            }
            alert_ins = await db.hospital_sos.insert_one(alert_doc)
            alert_id = str(alert_ins.inserted_id)

            # Mark ambulance unavailable
            await db.ambulances.update_one(
                {"vehicle_id": nearest_amb["vehicle_id"]},
                {"$set": {"available": False, "assigned_alert_id": alert_id}}
            )

            # Push to ambulance WebSocket
            vid = nearest_amb["vehicle_id"]
            if vid in ambulance_connections:
                try:
                    await ambulance_connections[vid].send_json({
                        "type": "new_assignment",
                        "alert_id": alert_id,
                        "patient_intake": updated,
                        "risk_result": risk,
                        "patient_lat": lat,
                        "patient_lng": lng,
                        "patient_location": updated.get("gps_address") or updated.get("address", ""),
                        "route_polyline": route_polyline,
                        "hospital": best_hospital,
                    })
                except Exception:
                    pass

            # Save hospital record for hospital dashboard
            await db.hospital_records.insert_one({
                "patient": updated.get("name", "Unknown"),
                "age": updated.get("age", 0),
                "gender": updated.get("gender", "Unknown"),
                "risk": risk["risk_score"],
                "severity": risk["severity"],
                "symptoms": updated.get("symptoms", updated.get("problem", "")),
                "doctorNotes": f"AI Intake: {risk['summary']}",
                "vitals": None,
                "location": updated.get("gps_address") or updated.get("address", ""),
                "ambulanceStatus": "En-route",
                "time": "just now",
                "status": "pending",
                "requiredFacilities": required_facs,
                "patient_intake": updated,
                "alert_id": alert_id,
                "assigned_hospital": best_hospital,
                "created_at": _now(),
            })

        dispatch_result = {
            "alert_id": alert_id,
            "ambulance": nearest_amb,
            "hospital": best_hospital,
            "route_polyline": route_polyline,
            "message": "Ambulance dispatched! Help is on the way." if nearest_amb else "Alert sent — no ambulances currently available.",
        }

    # Update session in DB
    update_fields = {
        "stage": result["next_stage"],
        "is_complete": result["is_complete"],
        "collected_data": result["updated_collected"],
        "$push": {"messages": {"$each": [user_msg, ai_msg]}},
    }
    if result["risk_result"]:
        update_fields["risk_result"] = result["risk_result"]
    if dispatch_result:
        update_fields["dispatch_result"] = dispatch_result

    push_op = update_fields.pop("$push", None)
    await db.chatbot_sessions.update_one({"_id": ObjectId(body.session_id)}, {"$set": update_fields})
    if push_op:
        await db.chatbot_sessions.update_one({"_id": ObjectId(body.session_id)}, {"$push": push_op})

    return ChatMessageResponse(
        ai_message=result["ai_message"],
        stage=result["next_stage"],
        is_complete=result["is_complete"],
        collected_data=result["updated_collected"] if result["is_complete"] else None,
        risk_result=result["risk_result"],
        dispatch_result=dispatch_result,
    )


@router.get("/session/{session_id}")
async def get_session(session_id: str, db=Depends(get_db)):
    """Get full session with messages and collected data."""
    try:
        session = await db.chatbot_sessions.find_one({"_id": ObjectId(session_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid session ID")
    if not session:
        raise HTTPException(status_code=404, detail="Not found")
    session["id"] = str(session.pop("_id"))
    for msg in session.get("messages", []):
        if "timestamp" in msg:
            msg["timestamp"] = msg["timestamp"].isoformat()
    if "created_at" in session:
        session["created_at"] = session["created_at"].isoformat()
    return session

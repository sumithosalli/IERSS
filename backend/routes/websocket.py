"""
WebSocket Connection Manager for real-time ambulance tracking.

Two channel types:
  /ws/ambulance/{vehicle_id}   - ambulance driver sends location updates
  /ws/tracking/{alert_id}      - user/hospital listens for ambulance position
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict, List
import json

router = APIRouter(tags=["websocket"])

# vehicle_id → WebSocket (one active socket per driver)
ambulance_connections: Dict[str, WebSocket] = {}

# alert_id → list of WebSocket (multiple watchers per alert)
tracking_connections: Dict[str, List[WebSocket]] = {}


class ConnectionManager:
    """Manages ambulance ↔ user WebSocket connections."""

    async def connect_ambulance(self, vehicle_id: str, ws: WebSocket):
        await ws.accept()
        ambulance_connections[vehicle_id] = ws

    def disconnect_ambulance(self, vehicle_id: str):
        ambulance_connections.pop(vehicle_id, None)

    async def connect_tracker(self, alert_id: str, ws: WebSocket):
        await ws.accept()
        tracking_connections.setdefault(alert_id, []).append(ws)

    def disconnect_tracker(self, alert_id: str, ws: WebSocket):
        listeners = tracking_connections.get(alert_id, [])
        if ws in listeners:
            listeners.remove(ws)

    async def broadcast_location(self, alert_id: str, payload: dict):
        """Send ambulance location to all watchers of this alert."""
        listeners = tracking_connections.get(alert_id, [])
        dead = []
        for ws in listeners:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_tracker(alert_id, ws)


manager = ConnectionManager()


# ────────────────────────────────────────────────────────────────────────────────
# 🚑  Ambulance → sends live location
# ────────────────────────────────────────────────────────────────────────────────

@router.websocket("/ws/ambulance/{vehicle_id}")
async def ambulance_ws(vehicle_id: str, websocket: WebSocket):
    """
    Ambulance driver connects here.
    It sends JSON:  {"lat": 12.97, "lng": 77.59, "alert_id": "..."}
    We forward it to all trackers watching that alert_id.
    """
    from database import get_db   # direct sync function returning DB
    db = get_db()

    await manager.connect_ambulance(vehicle_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            lat = data.get("lat")
            lng = data.get("lng")
            alert_id = data.get("alert_id", "")

            if lat is not None and lng is not None:
                # Persist latest location in DB
                await db.ambulances.update_one(
                    {"vehicle_id": vehicle_id},
                    {"$set": {"lat": lat, "lng": lng}}
                )
                # Push to watchers
                if alert_id:
                    await manager.broadcast_location(alert_id, {
                        "type": "location_update",
                        "vehicle_id": vehicle_id,
                        "lat": lat,
                        "lng": lng,
                    })
    except WebSocketDisconnect:
        manager.disconnect_ambulance(vehicle_id)


# ────────────────────────────────────────────────────────────────────────────────
# 👤  User/Hospital → receives live ambulance position
# ────────────────────────────────────────────────────────────────────────────────

@router.websocket("/ws/tracking/{alert_id}")
async def tracking_ws(alert_id: str, websocket: WebSocket):
    """
    User or hospital connects here to watch a specific alert.
    Receives  {"type": "location_update", "vehicle_id": ..., "lat": ..., "lng": ...}
    Also receives {"type": "assignment", ...} once dispatched.
    """
    await manager.connect_tracker(alert_id, websocket)
    try:
        while True:
            # Keep connection alive; user sends ping
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect_tracker(alert_id, websocket)

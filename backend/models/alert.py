from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class EmergencyAlertCreate(BaseModel):
    # Fields matching AmbulanceDashboard.jsx initialAlerts exactly
    name: str
    age: int
    gender: str
    risk: float                 # risk score (0-100)
    severity: str               # CRITICAL / HIGH / MODERATE / LOW
    symptoms: str
    location: str
    lat: float
    lng: float
    time: Optional[str] = None
    status: str = "pending"     # pending | dispatched


class EmergencyAlertDB(EmergencyAlertCreate):
    id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class HospitalSOSCreate(BaseModel):
    user_location: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    message: Optional[str] = None

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class Vitals(BaseModel):
    hr: Optional[float] = None
    spo2: Optional[float] = None
    temp: Optional[float] = None
    bp: Optional[str] = None


class DoctorAvailability(BaseModel):
    total: int = 0
    available: int = 0


class HospitalRecordCreate(BaseModel):
    patient: str
    age: Optional[int] = None
    gender: Optional[str] = None
    risk: float
    severity: str
    symptoms: Optional[str] = None
    doctorNotes: Optional[str] = None
    vitals: Optional[Vitals] = None
    location: Optional[str] = None
    ambulanceStatus: str = "Pending"
    time: Optional[str] = None
    status: str = "pending"                    # pending | accepted | referred
    requiredFacilities: List[str] = []
    # Chatbot / AI intake data
    patient_intake: Optional[Dict[str, Any]] = None
    alert_id: Optional[str] = None
    assigned_hospital: Optional[Dict[str, Any]] = None


class HospitalRecordDB(HospitalRecordCreate):
    id: str


class Hospital(BaseModel):
    """Matches the hospitals collection and seed.py HOSPITALS list exactly."""
    hospital_id: Optional[str] = None           # e.g. "HOSP001"
    name: str
    lat: float
    lng: float
    address: Optional[str] = None
    phone: Optional[str] = None

    beds_total: int = 50
    beds_available: int = 20
    icu_total: int = 10
    icu_available: int = 4
    ventilators: int = 5

    facilities: List[str] = []
    # doctors: {specialty: {total: int, available: int}} — matches seed v4
    doctors: Dict[str, Any] = {}
    status: str = "available"                   # available | near_capacity | full
    staff_account: Optional[str] = None         # links to hospital_accounts.username


class HospitalDB(Hospital):
    id: str


class HospitalBedUpdate(BaseModel):
    """Body for PATCH /hospitals/{id}/beds."""
    beds_available: Optional[int] = None
    icu_available: Optional[int] = None
    ventilators: Optional[int] = None

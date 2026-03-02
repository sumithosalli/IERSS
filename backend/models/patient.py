from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class PatientCreate(BaseModel):
    age: Optional[int] = None
    gender: Optional[str] = None
    conditions: List[str] = []
    medications: Optional[str] = None
    symptoms: Optional[str] = None
    heart_rate: Optional[float] = None
    spo2: Optional[float] = None
    temperature: Optional[float] = None
    blood_pressure: Optional[str] = None
    location: Optional[str] = None


class PatientDB(PatientCreate):
    id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

from pydantic import BaseModel
from typing import Optional


class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    """JWT login response — all fields match what auth.py returns and AuthContext expects."""
    access_token: str
    token_type: str = "bearer"
    role: str                               # "ambulance" | "hospital"
    full_name: str
    username: str                           # needed by HospitalDashboard to match staff_account
    # Ambulance-specific
    vehicle_id: Optional[str] = None
    # Hospital-specific
    hospital_name: Optional[str] = None
    hospital_id: Optional[str] = None      # e.g. "HOSP001" — for facility lookup

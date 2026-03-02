from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class ChatMessage(BaseModel):
    role: str            # "ai" | "user"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class CollectedData(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    gps_address: Optional[str] = None   # auto-detected from browser GPS
    lat: Optional[float] = None
    lng: Optional[float] = None
    problem: Optional[str] = None
    problem_stage: Optional[str] = None   # mild / moderate / severe / critical
    symptoms: Optional[str] = None
    age: Optional[str] = None
    gender: Optional[str] = None


class ChatSessionCreate(BaseModel):
    gps_lat: Optional[float] = None
    gps_lng: Optional[float] = None
    gps_address: Optional[str] = None   # pre-filled by Nominatim on frontend


class ChatSessionResponse(BaseModel):
    session_id: str
    ai_message: str     # first question
    stage: str          # current intake stage


class ChatMessageRequest(BaseModel):
    session_id: str
    user_message: str


class ChatMessageResponse(BaseModel):
    ai_message: str
    stage: str
    is_complete: bool = False
    collected_data: Optional[Dict[str, Any]] = None
    risk_result: Optional[Dict[str, Any]] = None
    dispatch_result: Optional[Dict[str, Any]] = None

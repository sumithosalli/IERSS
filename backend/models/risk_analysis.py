from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class RiskFactor(BaseModel):
    label: str
    value: float


class DeteriorationPoint(BaseModel):
    time_label: str
    probability: float


class RiskAnalysisResult(BaseModel):
    patient_id: str
    risk_score: float              # maps to riskScore in RiskAnalysis.jsx
    severity: str                  # HIGH / MODERATE / LOW / CRITICAL
    confidence: float              # maps to confidence
    factors: List[RiskFactor]      # maps to factors[] (label, value)
    deterioration_prob: float      # maps to deteriorationProb
    deterioration_timeline: List[DeteriorationPoint]  # maps to line chart data
    ai_model_used: str = "gemini"  # "gemini" or "huggingface"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class RiskAnalysisRequest(BaseModel):
    patient_id: Optional[str] = None
    # inline patient data (for quick analysis without saving patient first)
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

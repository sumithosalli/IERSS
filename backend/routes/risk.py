from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId
from database import get_db
from models.risk_analysis import RiskAnalysisRequest, RiskAnalysisResult
from agents.risk_agent import analyze_patient_risk
from datetime import datetime

router = APIRouter(prefix="/api/risk", tags=["risk"])


def serialize_risk(doc) -> dict:
    doc["id"] = str(doc["_id"])
    doc.pop("_id", None)
    return doc


@router.post("/analyze")
async def analyze_risk(request: RiskAnalysisRequest, db=Depends(get_db)):
    """
    Run AI risk analysis on a patient.
    Accepts either patient_id (fetches from DB) or inline patient data.
    Saves result to DB and returns it.
    """
    patient_data = {}

    if request.patient_id:
        try:
            patient_doc = await db.patients.find_one({"_id": ObjectId(request.patient_id)})
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid patient ID")
        if not patient_doc:
            raise HTTPException(status_code=404, detail="Patient not found")
        patient_data = {k: v for k, v in patient_doc.items() if k != "_id"}
    else:
        # Use inline data from request
        patient_data = request.dict(exclude={"patient_id"})

    # Call LangGraph agent
    ai_result = await analyze_patient_risk(patient_data)

    # Build the record
    record = {
        "patient_id": request.patient_id or "anonymous",
        "risk_score": ai_result.get("risk_score", 0),
        "severity": ai_result.get("severity", "LOW"),
        "confidence": ai_result.get("confidence", 70),
        "factors": ai_result.get("factors", []),
        "deterioration_prob": ai_result.get("deterioration_prob", 0),
        "deterioration_timeline": ai_result.get("deterioration_timeline", []),
        "ai_model_used": ai_result.get("ai_model_used", "rule_based"),
        "created_at": datetime.utcnow(),
    }

    result = await db.risk_results.insert_one(record)
    record["id"] = str(result.inserted_id)
    return record


@router.get("/{patient_id}")
async def get_risk_result(patient_id: str, db=Depends(get_db)):
    """Get the most recent risk analysis result for a patient."""
    doc = await db.risk_results.find_one(
        {"patient_id": patient_id},
        sort=[("created_at", -1)]
    )
    if not doc:
        raise HTTPException(status_code=404, detail="No risk analysis found for this patient")
    return serialize_risk(doc)


@router.get("/result/{result_id}")
async def get_risk_by_id(result_id: str, db=Depends(get_db)):
    """Get risk analysis result by its own ID."""
    try:
        doc = await db.risk_results.find_one({"_id": ObjectId(result_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid result ID")
    if not doc:
        raise HTTPException(status_code=404, detail="Risk result not found")
    return serialize_risk(doc)

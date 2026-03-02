"""
Config route: serves static content from the database
(privacy_badges, action_config, risk_defaults, conditions).
"""
from fastapi import APIRouter, Depends
from database import get_db

router = APIRouter(prefix="/api/config", tags=["config"])


@router.get("/privacy-badges")
async def get_privacy_badges(db=Depends(get_db)):
    docs = []
    async for doc in db.privacy_badges.find({}, {"_id": 0}):
        docs.append(doc)
    return docs


@router.get("/action-config")
async def get_action_config(db=Depends(get_db)):
    """Returns the emergency action config object {critical, moderate, low}"""
    doc = await db.action_config.find_one({}, {"_id": 0})
    return doc or {}


@router.get("/risk-defaults")
async def get_risk_defaults(db=Depends(get_db)):
    """Default risk display values shown when no result_id is present."""
    doc = await db.risk_defaults.find_one({}, {"_id": 0})
    return doc or {}


@router.get("/conditions")
async def get_conditions(db=Depends(get_db)):
    """List of medical conditions for the PatientInput form."""
    doc = await db.form_config.find_one({"type": "conditions"}, {"_id": 0})
    return doc.get("values", []) if doc else []

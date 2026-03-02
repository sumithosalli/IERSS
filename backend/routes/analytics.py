from fastapi import APIRouter, Depends
from database import get_db

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("")
async def get_analytics(db=Depends(get_db)):
    """Return the full admin dashboard analytics data from MongoDB."""
    doc = await db.analytics.find_one({}, sort=[("_id", -1)])
    if not doc:
        return {}
    doc.pop("_id", None)
    return doc

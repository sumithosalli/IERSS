from fastapi import APIRouter, Depends
from database import get_db

router = APIRouter(prefix="/api/home", tags=["home"])


@router.get("/features")
async def get_features(db=Depends(get_db)):
    """Return the home page features list from MongoDB."""
    features = []
    async for doc in db.features.find():
        doc.pop("_id", None)
        features.append(doc)
    return features

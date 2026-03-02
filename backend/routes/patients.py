from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId
from database import get_db
from models.patient import PatientCreate, PatientDB
from datetime import datetime

router = APIRouter(prefix="/api/patients", tags=["patients"])


def serialize_patient(doc) -> dict:
    doc["id"] = str(doc["_id"])
    doc.pop("_id", None)
    return doc


@router.post("", response_model=PatientDB)
async def create_patient(patient: PatientCreate, db=Depends(get_db)):
    data = patient.dict()
    data["created_at"] = datetime.utcnow()
    result = await db.patients.insert_one(data)
    data["id"] = str(result.inserted_id)
    return data


@router.get("", response_model=list[PatientDB])
async def list_patients(db=Depends(get_db)):
    patients = []
    async for doc in db.patients.find():
        patients.append(serialize_patient(doc))
    return patients


@router.get("/{patient_id}", response_model=PatientDB)
async def get_patient(patient_id: str, db=Depends(get_db)):
    try:
        doc = await db.patients.find_one({"_id": ObjectId(patient_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid patient ID")
    if not doc:
        raise HTTPException(status_code=404, detail="Patient not found")
    return serialize_patient(doc)

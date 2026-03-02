from fastapi import APIRouter, HTTPException, Depends, status
from passlib.context import CryptContext
from database import get_db
from models.user import UserLogin, Token
from auth.jwt import create_access_token

router = APIRouter(prefix="/api/auth", tags=["auth"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


@router.post("/login", response_model=Token)
async def login(credentials: UserLogin, db=Depends(get_db)):
    """
    Login for ambulance drivers and hospital staff.
    Returns full Token with username, role, vehicle_id / hospital_id.
    Checks ambulance_drivers first, then hospital_accounts.
    """
    username = credentials.username.strip()
    password = credentials.password

    # ── Try ambulance_drivers collection ─────────────────────────────────────
    amb = await db.ambulance_drivers.find_one({"username": username})
    if amb and verify_password(password, amb["password_hash"]):
        token = create_access_token({
            "sub":        username,
            "role":       "ambulance",
            "full_name":  amb.get("full_name", ""),
            "vehicle_id": amb.get("vehicle_id", ""),
        })
        return Token(
            access_token=token,
            role="ambulance",
            username=username,
            full_name=amb.get("full_name", ""),
            vehicle_id=amb.get("vehicle_id", ""),
        )

    # ── Try hospital_accounts collection ─────────────────────────────────────
    hosp_acc = await db.hospital_accounts.find_one({"username": username})
    if hosp_acc and verify_password(password, hosp_acc["password_hash"]):
        # Look up the hospital record to get hospital_id
        hospital_name = hosp_acc.get("hospital_name", "")
        hospital_id   = hosp_acc.get("hospital_id", "")
        # Fallback: search hospitals collection by staff_account
        if not hospital_id:
            hosp_doc = await db.hospitals.find_one({"staff_account": username})
            if hosp_doc:
                hospital_id = hosp_doc.get("hospital_id", str(hosp_doc.get("_id", "")))

        token = create_access_token({
            "sub":           username,
            "role":          "hospital",
            "full_name":     hosp_acc.get("full_name", ""),
            "hospital_name": hospital_name,
            "hospital_id":   hospital_id,
        })
        return Token(
            access_token=token,
            role="hospital",
            username=username,
            full_name=hosp_acc.get("full_name", ""),
            hospital_name=hospital_name,
            hospital_id=hospital_id,
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect username or password",
    )

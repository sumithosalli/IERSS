"""
IERSS Seed Script v4 — Unique credentials, full facility data, all collections.
Run: python seed.py
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext
from config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def h(plain: str) -> str:
    return pwd_context.hash(plain)


# ── Unique ambulance driver credentials ───────────────────────────────────────
AMBULANCE_DRIVERS = [
    {"username": "ravi_amb1",  "password_hash": h("Rk@Amb#2024"), "full_name": "Ravi Kumar",   "vehicle_id": "AMB001", "phone": "9876541001", "role": "ambulance"},
    {"username": "suresh_amb2","password_hash": h("Sr@Amb#2024"), "full_name": "Suresh Rao",   "vehicle_id": "AMB002", "phone": "9876541002", "role": "ambulance"},
    {"username": "kiran_amb3", "password_hash": h("Kp@Amb#2024"), "full_name": "Kiran Patil",  "vehicle_id": "AMB003", "phone": "9876541003", "role": "ambulance"},
    {"username": "deepa_amb4", "password_hash": h("Dn@Amb#2024"), "full_name": "Deepa Naik",   "vehicle_id": "AMB004", "phone": "9876541004", "role": "ambulance"},
    {"username": "mahesh_amb5","password_hash": h("Mg@Amb#2024"), "full_name": "Mahesh Gowda", "vehicle_id": "AMB005", "phone": "9876541005", "role": "ambulance"},
]

# ── Unique hospital staff credentials ─────────────────────────────────────────
HOSPITAL_ACCOUNTS = [
    {"username": "dr_priya_cgh",  "password_hash": h("PrS@Hosp#2024"), "full_name": "Dr. Priya Sharma", "hospital_name": "City General Hospital",  "hospital_id": "HOSP001", "specialty": "Cardiology",   "role": "hospital"},
    {"username": "dr_anil_apollo","password_hash": h("AnV@Hosp#2024"), "full_name": "Dr. Anil Verma",   "hospital_name": "Apollo Emergency Care",   "hospital_id": "HOSP003", "specialty": "Emergency",    "role": "hospital"},
    {"username": "dr_neha_nmc",   "password_hash": h("NhR@Hosp#2024"), "full_name": "Dr. Neha Reddy",   "hospital_name": "National Medical Center", "hospital_id": "HOSP002", "specialty": "Neurology",    "role": "hospital"},
]

# ── Ambulance fleet ────────────────────────────────────────────────────────────
AMBULANCES = [
    {"vehicle_id": "AMB001", "driver": "Ravi Kumar",   "phone": "9876541001", "lat": 12.9650, "lng": 77.5900, "available": True,  "assigned_alert_id": None, "status": "available"},
    {"vehicle_id": "AMB002", "driver": "Suresh Rao",   "phone": "9876541002", "lat": 12.9800, "lng": 77.6050, "available": True,  "assigned_alert_id": None, "status": "available"},
    {"vehicle_id": "AMB003", "driver": "Kiran Patil",  "phone": "9876541003", "lat": 12.9600, "lng": 77.6200, "available": True,  "assigned_alert_id": None, "status": "available"},
    {"vehicle_id": "AMB004", "driver": "Deepa Naik",   "phone": "9876541004", "lat": 12.9750, "lng": 77.5800, "available": True,  "assigned_alert_id": None, "status": "available"},
    {"vehicle_id": "AMB005", "driver": "Mahesh Gowda", "phone": "9876541005", "lat": 12.9880, "lng": 77.5940, "available": True,  "assigned_alert_id": None, "status": "available"},
]

# ── Hospitals with complete facility data ──────────────────────────────────────
HOSPITALS = [
    {
        "hospital_id": "HOSP001",
        "name": "City General Hospital",
        "lat": 12.9756, "lng": 77.6010,
        "address": "JC Road, Bangalore 560002",
        "phone": "080-22001100",
        "beds_total": 80,  "beds_available": 32,
        "icu_total":  12,  "icu_available": 4,
        "ventilators": 6,
        "facilities": ["ICU", "Cardiac Cath Lab", "CT Scan", "Blood Bank", "General Ward", "Pathology Lab", "ECG", "X-Ray"],
        "doctors": {
            "Cardiologist": {"total": 3, "available": 2},
            "General Physician": {"total": 6, "available": 4},
            "Surgeon": {"total": 4, "available": 2},
            "Radiologist": {"total": 2, "available": 1},
        },
        "status": "available",
        "staff_account": "dr_priya_cgh",
    },
    {
        "hospital_id": "HOSP002",
        "name": "National Medical Center",
        "lat": 12.9680, "lng": 77.5880,
        "address": "Rajajinagar, Bangalore 560010",
        "phone": "080-23002200",
        "beds_total": 60, "beds_available": 8,
        "icu_total":  8,  "icu_available": 2,
        "ventilators": 3,
        "facilities": ["ICU", "Neurology", "CT Scan", "MRI", "Blood Bank", "General Ward", "Pathology Lab"],
        "doctors": {
            "Neurologist": {"total": 3, "available": 2},
            "General Physician": {"total": 5, "available": 3},
            "Radiologist": {"total": 2, "available": 1},
        },
        "status": "near_capacity",
        "staff_account": "dr_neha_nmc",
    },
    {
        "hospital_id": "HOSP003",
        "name": "Apollo Emergency Care",
        "lat": 12.9790, "lng": 77.5990,
        "address": "Bannerghatta Road, Bangalore 560076",
        "phone": "080-26006600",
        "beds_total": 120, "beds_available": 55,
        "icu_total":  20,  "icu_available": 7,
        "ventilators": 10,
        "facilities": ["ICU", "Cardiac Cath Lab", "CT Scan", "MRI", "Blood Bank", "Burn Unit", "Surgery",
                       "Trauma Care", "Pulmonology", "Neurology", "General Ward", "Pathology Lab", "Ventilator", "ECG", "X-Ray"],
        "doctors": {
            "Cardiologist":    {"total": 4, "available": 3},
            "Neurologist":     {"total": 3, "available": 2},
            "Surgeon":         {"total": 5, "available": 4},
            "Pulmonologist":   {"total": 3, "available": 2},
            "General Physician": {"total": 8, "available": 6},
            "Radiologist":     {"total": 3, "available": 2},
        },
        "status": "available",
        "staff_account": "dr_anil_apollo",
    },
]

FEATURES = [
    {"icon": "Brain",       "title": "Multimodal AI",                 "desc": "Processes text, voice, images, and vitals simultaneously for comprehensive risk assessment.",         "color": "teal"},
    {"icon": "TrendingUp",  "title": "Early Deterioration Prediction","desc": "Predicts probability of clinical deterioration within the next 2 hours using time-series models.",   "color": "blue"},
    {"icon": "Truck",       "title": "Ambulance Optimization",        "desc": "Haversine + OSRM routing — nearest ambulance dispatched with actual road routes.",                    "color": "amber"},
    {"icon": "Lock",        "title": "Privacy-Preserving AI",         "desc": "Federated learning ensures patient data never leaves the local environment.",                         "color": "green"},
    {"icon": "BarChart3",   "title": "Population Analytics",          "desc": "Aggregated, anonymized insights for public health surveillance and resource planning.",                "color": "red"},
]

# Seed alerts are real incoming emergencies (no more static demo data)
ALERTS = [
    {"name": "Ramesh Kumar", "age": 58, "gender": "Male", "risk": 92, "severity": "CRITICAL",
     "symptoms": "Severe chest pain, breathlessness, sweating",
     "location": "MG Road, Bangalore", "lat": 12.9750, "lng": 77.6000,
     "time": "just now", "status": "pending"},
    {"name": "Priya Sharma", "age": 34, "gender": "Female", "risk": 78, "severity": "HIGH",
     "symptoms": "Difficulty breathing, low SpO2, coughing blood",
     "location": "Jayanagar 4th Block", "lat": 12.9250, "lng": 77.5830,
     "time": "just now", "status": "pending"},
    {"name": "Anil Verma", "age": 72, "gender": "Male", "risk": 65, "severity": "HIGH",
     "symptoms": "Sudden weakness on left side, slurred speech",
     "location": "Koramangala", "lat": 12.9350, "lng": 77.6120,
     "time": "just now", "status": "pending"},
]

HOSPITAL_RECORDS = [
    {"patient": "Ramesh Kumar", "age": 58, "gender": "Male", "risk": 92, "severity": "CRITICAL",
     "symptoms": "Severe chest pain, breathlessness",
     "doctorNotes": "AI Intake: Suspected acute MI. Needs catheterization lab.",
     "vitals": {"hr": 120, "spo2": 85, "temp": 99.1, "bp": "170/100"},
     "location": "MG Road", "ambulanceStatus": "En-Route to Patient",
     "time": "just now", "status": "pending",
     "requiredFacilities": ["ICU", "Cardiac Cath Lab", "Blood Bank", "ECG"],
     "patient_intake": {"name": "Ramesh Kumar", "address": "MG Road, Bangalore", "problem": "Severe chest pain", "problem_stage": "Critical", "gps_address": None, "required_facilities": ["ICU", "Cardiac Cath Lab", "Blood Bank", "ECG"]},
     "alert_id": None, "assigned_hospital": None},
    {"patient": "Priya Sharma", "age": 34, "gender": "Female", "risk": 78, "severity": "HIGH",
     "symptoms": "Difficulty breathing, low SpO2",
     "doctorNotes": "AI Intake: Possible pulmonary embolism.",
     "vitals": {"hr": 108, "spo2": 88, "temp": 100.4, "bp": "140/90"},
     "location": "Jayanagar", "ambulanceStatus": "En-Route to Patient",
     "time": "just now", "status": "pending",
     "requiredFacilities": ["ICU", "CT Scan", "Pulmonology", "Ventilator"],
     "patient_intake": {"name": "Priya Sharma", "address": "Jayanagar 4th Block", "problem": "Breathing difficulty", "problem_stage": "Severe", "gps_address": None, "required_facilities": ["ICU", "CT Scan", "Pulmonology", "Ventilator"]},
     "alert_id": None, "assigned_hospital": None},
]

ANALYTICS = {
    "metrics": [
        {"label": "Total Cases",      "value": "12,847", "change": "+12%", "up": True,  "icon": "Users",         "color": "teal"},
        {"label": "High Risk Cases",  "value": "2,341",  "change": "+8%",  "up": True,  "icon": "AlertTriangle", "color": "red"},
        {"label": "Avg Response Time","value": "11.2 min","change": "-18%","up": False, "icon": "Clock",         "color": "blue"},
        {"label": "ICU Occupancy",    "value": "78%",    "change": "+3%",  "up": True,  "icon": "BedDouble",     "color": "amber"},
    ],
    "trend_data": {
        "labels": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "datasets": [
            {"label": "Emergency Cases", "data": [145, 132, 168, 184, 157, 198, 176]},
            {"label": "High Risk",       "data": [28,  31,  42,  38,  35,  48,  41]},
        ]
    },
    "severity_data": {"labels": ["Low Risk", "Moderate Risk", "High Risk", "Critical"], "data": [42, 28, 18, 12]},
    "age_data": {"labels": ["0-18", "19-30", "31-45", "46-60", "61-75", "75+"], "data": [820, 1540, 2890, 3420, 2650, 1527]},
    "routing_data": {
        "labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
        "datasets": [
            {"label": "Before AI", "data": [18.5, 19.2, 17.8, 20.1, 18.9, 19.5]},
            {"label": "After AI",  "data": [12.3, 11.8, 11.2, 12.5, 10.9, 11.4]},
        ]
    },
}


# ── Admin privacy badges ──────────────────────────────────────────────────────
PRIVACY_BADGES = [
    {"icon": "Lock",   "title": "Encrypted Data",       "desc": "AES-256 + TLS encryption"},
    {"icon": "Shield", "title": "Privacy Preserved",    "desc": "Federated learning architecture"},
    {"icon": "Eye",    "title": "No Diagnosis Claim",   "desc": "Decision support only"},
    {"icon": "Brain",  "title": "AI Transparency",      "desc": "Confidence intervals provided"},
]

# ── Emergency page action config ───────────────────────────────────────────────
ACTION_CONFIG = {
    "critical": {
        "title": "Call Ambulance Immediately",
        "desc":  "Risk level is critically high. Immediate emergency transport is recommended.",
        "icon":  "Ambulance", "color": "red", "badge": "badge-high",
    },
    "moderate": {
        "title": "Visit Nearest Hospital",
        "desc":  "Risk level is elevated. Please visit the nearest hospital within 1 hour.",
        "icon":  "Hospital", "color": "amber", "badge": "badge-moderate",
    },
    "low": {
        "title": "Home Monitoring Suggested",
        "desc":  "Risk level is manageable. Continue monitoring vitals at home.",
        "icon":  "Home", "color": "green", "badge": "badge-low",
    },
}

# ── RiskAnalysis demo defaults ────────────────────────────────────────────────
RISK_DEFAULTS = {
    "riskScore": 82,
    "severity":  "HIGH",
    "confidence": 87,
    "factors": [
        {"label": "Chest Pain",     "value": 92},
        {"label": "Low SpO2",       "value": 85},
        {"label": "Breathlessness", "value": 78},
        {"label": "Age Factor",     "value": 65},
        {"label": "Hypertension",   "value": 58},
        {"label": "Heart Rate",     "value": 42},
    ],
    "deteriorationProb": 63,
    "deteriorationTimeline": [
        {"time_label": "Now",   "probability": 32},
        {"time_label": "+30m",  "probability": 40},
        {"time_label": "+1h",   "probability": 48},
        {"time_label": "+1.5h", "probability": 55},
        {"time_label": "+2h",   "probability": 63},
    ],
}

# ── PatientInput form conditions list ─────────────────────────────────────────
FORM_CONFIG_CONDITIONS = {
    "type": "conditions",
    "values": [
        "Diabetes", "Hypertension", "Asthma", "Heart Disease",
        "COPD", "Stroke History", "Kidney Disease", "Cancer",
        "Epilepsy", "None",
    ],
}

async def seed():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.DB_NAME]

    async def drop_and_seed(name, docs):
        await db[name].drop()
        await db[name].insert_many(docs)
        print(f"✓  Re-seeded  {len(docs):>2}  {name}")

    async def seed_if_empty(name, docs):
        if await db[name].count_documents({}) == 0:
            await db[name].insert_many(docs)
            print(f"✓  Seeded     {len(docs):>2}  {name}")
        else:
            print(f"   Skipped   {name} (already has data)")

    # Always re-seed credentials and core config collections
    await drop_and_seed("ambulance_drivers", AMBULANCE_DRIVERS)
    await drop_and_seed("hospital_accounts",  HOSPITAL_ACCOUNTS)
    await drop_and_seed("ambulances",         AMBULANCES)
    await drop_and_seed("hospitals",          HOSPITALS)
    await drop_and_seed("features",           FEATURES)

    # Config collections (always re-seed — these are static UI config)
    await drop_and_seed("privacy_badges", PRIVACY_BADGES)
    await db.action_config.drop()
    await db.action_config.insert_one(ACTION_CONFIG)
    print("✓  Re-seeded   1  action_config")
    await db.risk_defaults.drop()
    await db.risk_defaults.insert_one(RISK_DEFAULTS)
    print("✓  Re-seeded   1  risk_defaults")
    await db.form_config.drop()
    await db.form_config.insert_one(FORM_CONFIG_CONDITIONS)
    print("✓  Re-seeded   1  form_config (conditions)")

    # Only seed transactional data if empty (preserve live data)
    await seed_if_empty("alerts",            ALERTS)
    await seed_if_empty("hospital_records",  HOSPITAL_RECORDS)

    if await db.analytics.count_documents({}) == 0:
        await db.analytics.insert_one(ANALYTICS)
        print("✓  Seeded      1  analytics")
    else:
        await db.analytics.drop()
        await db.analytics.insert_one(ANALYTICS)
        print("✓  Re-seeded   1  analytics")

    client.close()

    print("\n" + "="*52)
    print("✅  IERSS Database Seeded Successfully!")
    print("="*52)
    print(f"\n  DB: {settings.DB_NAME} @ {settings.MONGO_URI}")
    print("\n📋  Login Credentials (UNIQUE — no shared passwords):")
    print("\n  🚑  Ambulance Drivers:")
    for d in AMBULANCE_DRIVERS:
        # Extract the plain password from username pattern for display
        p = {"ravi_amb1":"Rk@Amb#2024","suresh_amb2":"Sr@Amb#2024","kiran_amb3":"Kp@Amb#2024",
             "deepa_amb4":"Dn@Amb#2024","mahesh_amb5":"Mg@Amb#2024"}.get(d["username"])
        print(f"     {d['username']:<15} / {p}   ({d['full_name']} · {d['vehicle_id']})")
    print("\n  🏥  Hospital Staff:")
    for h_acc in HOSPITAL_ACCOUNTS:
        p = {"dr_priya_cgh":"PrS@Hosp#2024","dr_anil_apollo":"AnV@Hosp#2024","dr_neha_nmc":"NhR@Hosp#2024"}.get(h_acc["username"])
        print(f"     {h_acc['username']:<18} / {p}   ({h_acc['full_name']})")
    print()


if __name__ == "__main__":
    asyncio.run(seed())

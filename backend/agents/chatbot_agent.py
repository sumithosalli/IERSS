"""
IERSS Voice AI Chatbot Agent
Flow: greeting → name → address → problem → problem_stage → risk_assessment

Stage mechanics:
- session opens at stage='name'  (greeting AI message already sent)
- user answers → stage advances: name→address→problem→problem_stage→risk_assessment
- is_complete fires when next_stage == 'risk_assessment'
"""
import json
from typing import Optional

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
    _HAS_GEMINI = True
except ImportError:
    _HAS_GEMINI = False

try:
    from langchain_huggingface import HuggingFaceEndpoint
    _HAS_HF = True
except ImportError:
    _HAS_HF = False

from config import settings

# ── Stage Definitions ─────────────────────────────────────────────────────────
# STAGES[0] = 'name' is the FIRST user-answer stage (greeting is AI-only)
STAGES = ["name", "address", "problem", "problem_stage", "risk_assessment"]

# Fallback prompts when LLM is unavailable.
# Key = stage the user just completed; Value = question to ask for NEXT stage.
NEXT_QUESTIONS = {
    "name":          "Thank you. What is your current address or location?",
    "address":       "Got it. Can you describe what medical problem or emergency you're experiencing?",
    "problem":       "I understand. How severe would you rate it? Please say: Mild, Moderate, Severe, or Critical.",
    "problem_stage": None,           # handled by is_complete path
}

SEVERITY_MAP = {
    "mild":     ("LOW",      25),
    "moderate": ("MODERATE", 50),
    "severe":   ("HIGH",     75),
    "critical": ("CRITICAL", 92),
}

FACILITY_MAP = {
    "chest pain":   ["ICU", "Cardiac Cath Lab", "Blood Bank", "ECG"],
    "heart attack": ["ICU", "Cardiac Cath Lab", "Blood Bank"],
    "heart":        ["ICU", "Cardiac Cath Lab", "Blood Bank"],
    "breathing":    ["ICU", "Ventilator", "Pulmonology"],
    "breath":       ["ICU", "Ventilator", "Pulmonology"],
    "stroke":       ["ICU", "CT Scan", "Neurology", "MRI"],
    "accident":     ["ICU", "Surgery", "Blood Bank", "Trauma Care"],
    "burn":         ["ICU", "Surgery", "Burn Unit"],
    "bleeding":     ["Blood Bank", "Surgery", "ICU"],
    "fracture":     ["Surgery", "X-Ray", "Orthopedic"],
    "fever":        ["General Ward", "Pathology Lab"],
    "unconscious":  ["ICU", "CT Scan", "Neurology"],
    "diabetic":     ["General Ward", "ICU"],
    "seizure":      ["ICU", "Neurology", "CT Scan"],
    "poison":       ["ICU", "Gastroenterology", "Blood Bank"],
    "covid":        ["ICU", "Ventilator", "General Ward"],
}


# ── LLM Factory ───────────────────────────────────────────────────────────────

def _get_llm():
    if _HAS_GEMINI and settings.GEMINI_API_KEY:
        try:
            return ChatGoogleGenerativeAI(
                model="gemini-1.5-flash",
                google_api_key=settings.GEMINI_API_KEY,
                temperature=0.4,
            )
        except Exception:
            pass
    if _HAS_HF and settings.HF_TOKEN and settings.HF_TOKEN not in ("", "your_huggingface_token_here"):
        try:
            return HuggingFaceEndpoint(
                repo_id="mistralai/Mistral-7B-Instruct-v0.2",
                huggingfacehub_api_token=settings.HF_TOKEN,
                temperature=0.3,
                max_new_tokens=200,
            )
        except Exception:
            pass
    return None


# ── Domain Helpers ────────────────────────────────────────────────────────────

def _infer_facilities(problem: str) -> list:
    p = (problem or "").lower()
    facilities = set()
    for keyword, facs in FACILITY_MAP.items():
        if keyword in p:
            facilities.update(facs)
    return list(facilities) if facilities else ["General Ward"]


def _infer_risk(problem: str, problem_stage: str) -> tuple:
    """Map user's severity answer + problem keywords → (label, score)."""
    stage_lower = (problem_stage or "").lower().strip()
    matched = "moderate"           # fallback
    for key in SEVERITY_MAP:
        if key in stage_lower:
            matched = key
            break
    label, base = SEVERITY_MAP[matched]
    # Boost score for high-acuity keywords in problem description
    high_kw = ["chest", "heart", "stroke", "unconscious", "bleeding", "breath", "seizure", "critical"]
    if any(kw in (problem or "").lower() for kw in high_kw):
        base = max(base, 75)
    return label, min(base, 99)


# ── Gemini / HF response ──────────────────────────────────────────────────────

async def _llm_response(llm, completed_stage: str, user_answer: str, collected: dict) -> Optional[str]:
    if not llm:
        return None
    try:
        current_idx = STAGES.index(completed_stage)
        next_stage  = STAGES[current_idx + 1] if current_idx + 1 < len(STAGES) else "risk_assessment"

        prompt = f"""You are a calm, professional emergency medical dispatcher AI assistant.
Keep your response SHORT — 1 to 2 sentences max. Be empathetic and clear.

Conversation so far: {json.dumps(collected, default=str)}
Patient just answered stage "{completed_stage}" with: "{user_answer}"
Next stage is: "{next_stage}"

Instructions per next stage:
- "address": Acknowledge their name warmly, ask for their exact location or address. (Only if GPS unavailable)
- "problem": Acknowledge the name (and GPS location if detected), ask what medical emergency or problem they are experiencing.
- "problem_stage": Acknowledge the problem clearly, then ask how severe it is — Mild, Moderate, Severe, or Critical.
- "risk_assessment": Tell them help is being dispatched immediately. Ask them to stay calm and stay on the line.

Respond ONLY with the message text. No labels, no JSON, no prefixes."""

        resp = await llm.ainvoke(prompt)
        content = resp.content.strip() if hasattr(resp, "content") else str(resp).strip()
        return content if content else None
    except Exception:
        return None


# ── Core agent function ───────────────────────────────────────────────────────

async def get_ai_response(stage: str, user_answer: str, collected: dict) -> dict:
    """
    Process user message for the given stage.
    Returns: { next_stage, ai_message, updated_collected, is_complete, risk_result }
    """
    updated = dict(collected)
    answer  = user_answer.strip()

    # ── 1. Persist answer into the right slot ──────────────────────────────
    if stage == "name":
        updated["name"] = answer

    elif stage == "address":
        # Only update address if GPS wasn't auto-detected
        if not updated.get("gps_address"):
            updated["address"] = answer
        # If GPS was detected, we still advance — don't ask again

    elif stage == "problem":
        updated["problem"]  = answer
        updated["symptoms"] = answer
        updated["required_facilities"] = _infer_facilities(answer)

    elif stage == "problem_stage":
        updated["problem_stage"] = answer

    # ── 2. Advance stage — skip 'address' when GPS already detected ──────────
    current_idx = STAGES.index(stage)
    next_idx    = current_idx + 1
    next_stage  = STAGES[next_idx] if next_idx < len(STAGES) else "risk_assessment"

    # If GPS is available, skip asking for address entirely
    if next_stage == "address" and updated.get("gps_address"):
        next_idx  += 1
        next_stage = STAGES[next_idx] if next_idx < len(STAGES) else "risk_assessment"

    is_complete = (next_stage == "risk_assessment")

    # ── 3. Build risk result when intake is done ───────────────────────────
    risk_result = None
    if is_complete:
        severity, risk_score = _infer_risk(
            updated.get("problem", ""),
            updated.get("problem_stage", ""),
        )
        updated["risk_score"] = risk_score
        updated["severity"]   = severity
        risk_result = {
            "risk_score":          risk_score,
            "severity":            severity,
            "required_facilities": updated.get("required_facilities", ["General Ward"]),
            "summary": (
                f"Patient {updated.get('name', 'Unknown')} at "
                f"{updated.get('gps_address') or updated.get('address', 'Unknown')}: "
                f"{updated.get('problem', 'Unknown')} — {severity} risk ({risk_score}%)"
            ),
        }

    # ── 4. Get AI message (LLM → fallback) ────────────────────────────────
    llm = _get_llm()
    ai_message = await _llm_response(llm, stage, answer, updated)

    if not ai_message:
        if is_complete:
            name       = updated.get("name", "")
            ai_message = (
                f"Thank you{', ' + name if name else ''}! "
                "I have all the information. An ambulance and hospital are being assigned to you right now. "
                "Please stay calm, stay on the line, and help will reach you shortly."
            )
        else:
            # NEXT_QUESTIONS keyed by completed stage → asks about next stage
            # When GPS skipped address, stage==name but next==problem, so we override
            if stage == "name" and next_stage == "problem" and updated.get("gps_address"):
                name = updated.get("name", "")
                ai_message = (
                    f"Thank you{', ' + name if name else ''}! "
                    f"I've already detected your location: {updated['gps_address']}. "
                    "What medical emergency or problem are you experiencing?"
                )
            else:
                ai_message = NEXT_QUESTIONS.get(stage) or "Please continue — what would you like to say?"

    return {
        "next_stage":        next_stage,
        "ai_message":        ai_message,
        "updated_collected": updated,
        "is_complete":       is_complete,
        "risk_result":       risk_result,
    }


# ── Session opener ────────────────────────────────────────────────────────────

def get_opening_message(gps_address: Optional[str] = None) -> dict:
    """
    Returns the greeting AI message. Session always starts at stage='name'.
    The opening message asks for the patient's name.
    """
    if gps_address:
        msg = (
            f"🚨 Emergency Response AI here. I've detected you're near {gps_address}. "
            "I'll assess your situation now — what is your name?"
        )
    else:
        msg = (
            "🚨 Emergency Response AI here. I'll help assess your emergency right away. "
            "May I know your name?"
        )
    return {"ai_message": msg, "stage": "name"}

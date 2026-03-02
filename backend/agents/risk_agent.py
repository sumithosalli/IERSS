"""
LangGraph-based risk analysis agent.
Primary: Google Gemini (gemini-1.5-flash)
Fallback: HuggingFace (text-generation)
"""
import json
import re
from typing import TypedDict, Optional, Any
from langgraph.graph import StateGraph, END
from config import settings


# ─── Agent State ───────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    patient_data: dict
    risk_result: Optional[dict]
    error: Optional[str]
    model_used: str


# ─── Helpers ───────────────────────────────────────────────────────────────────

def build_prompt(patient: dict) -> str:
    conditions = ", ".join(patient.get("conditions", [])) or "None"
    return f"""You are an emergency medical AI. Analyze the patient below and return ONLY valid JSON.

Patient:
- Age: {patient.get("age", "unknown")}
- Gender: {patient.get("gender", "unknown")}
- Known Conditions: {conditions}
- Current Medications: {patient.get("medications", "None")}
- Symptoms: {patient.get("symptoms", "None")}
- Heart Rate: {patient.get("heart_rate", "unknown")} bpm
- SpO2: {patient.get("spo2", "unknown")}%
- Temperature: {patient.get("temperature", "unknown")}°F
- Blood Pressure: {patient.get("blood_pressure", "unknown")}
- Location: {patient.get("location", "unknown")}

Return EXACTLY this JSON (no markdown, no extra text):
{{
  "risk_score": <0-100 number>,
  "severity": "<LOW|MODERATE|HIGH|CRITICAL>",
  "confidence": <0-100 number>,
  "factors": [
    {{"label": "<factor name>", "value": <0-100 number>}},
    {{"label": "<factor name>", "value": <0-100 number>}},
    {{"label": "<factor name>", "value": <0-100 number>}},
    {{"label": "<factor name>", "value": <0-100 number>}},
    {{"label": "<factor name>", "value": <0-100 number>}}
  ],
  "deterioration_prob": <0-100 number>,
  "deterioration_timeline": [
    {{"time_label": "Now", "probability": <number>}},
    {{"time_label": "+30m", "probability": <number>}},
    {{"time_label": "+1h", "probability": <number>}},
    {{"time_label": "+1.5h", "probability": <number>}},
    {{"time_label": "+2h", "probability": <number>}}
  ]
}}"""


def extract_json(text: str) -> dict:
    """Extract JSON from LLM response, stripping markdown if present."""
    text = text.strip()
    # Remove markdown code fences
    text = re.sub(r"```(?:json)?", "", text).strip("` \n")
    return json.loads(text)


def rule_based_fallback(patient: dict) -> dict:
    """Pure rule-based fallback when all AI models fail."""
    risk_score = 30.0
    factors = []

    hr = patient.get("heart_rate")
    spo2 = patient.get("spo2")
    temp = patient.get("temperature")
    symptoms = (patient.get("symptoms") or "").lower()
    conditions = patient.get("conditions", [])
    age = patient.get("age") or 0

    if hr:
        if hr > 120 or hr < 50:
            risk_score += 20
            factors.append({"label": "Abnormal Heart Rate", "value": 80})
        elif hr > 100:
            risk_score += 10
            factors.append({"label": "Elevated Heart Rate", "value": 55})

    if spo2:
        if spo2 < 90:
            risk_score += 25
            factors.append({"label": "Critical Low SpO2", "value": 90})
        elif spo2 < 95:
            risk_score += 15
            factors.append({"label": "Low SpO2", "value": 70})

    if temp:
        if temp > 103 or temp < 95:
            risk_score += 15
            factors.append({"label": "Abnormal Temperature", "value": 65})

    if any(w in symptoms for w in ["chest pain", "breathlessness", "stroke", "unconscious"]):
        risk_score += 25
        factors.append({"label": "Critical Symptoms", "value": 88})
    if any(w in symptoms for w in ["headache", "fever", "pain", "weakness"]):
        risk_score += 10
        factors.append({"label": "Significant Symptoms", "value": 60})

    if "Heart Disease" in conditions or "Stroke History" in conditions:
        risk_score += 15
        factors.append({"label": "Cardiac History", "value": 70})

    if age > 65:
        risk_score += 10
        factors.append({"label": "Age Factor", "value": 55})

    risk_score = min(risk_score, 100)

    if risk_score >= 80:
        severity = "CRITICAL"
    elif risk_score >= 60:
        severity = "HIGH"
    elif risk_score >= 40:
        severity = "MODERATE"
    else:
        severity = "LOW"

    # Ensure we have at least 5 factors
    default_factors = [
        {"label": "Vitals", "value": 40},
        {"label": "Symptoms", "value": 35},
        {"label": "Medical History", "value": 30},
        {"label": "Age Risk", "value": 25},
        {"label": "Conditions", "value": 20},
    ]
    while len(factors) < 5:
        factors.append(default_factors[len(factors)])

    det_base = risk_score * 0.4
    return {
        "risk_score": round(risk_score, 1),
        "severity": severity,
        "confidence": 72.0,
        "factors": factors[:6],
        "deterioration_prob": round(min(det_base + 10, 100), 1),
        "deterioration_timeline": [
            {"time_label": "Now", "probability": round(det_base, 1)},
            {"time_label": "+30m", "probability": round(det_base * 1.1, 1)},
            {"time_label": "+1h", "probability": round(det_base * 1.2, 1)},
            {"time_label": "+1.5h", "probability": round(det_base * 1.3, 1)},
            {"time_label": "+2h", "probability": round(min(det_base * 1.45, 100), 1)},
        ],
    }


# ─── Graph Nodes ───────────────────────────────────────────────────────────────

async def gemini_node(state: AgentState) -> AgentState:
    """Try Gemini first."""
    if not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY == "your_gemini_api_key_here":
        return {**state, "error": "No Gemini key configured", "model_used": ""}

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        llm = ChatGoogleGenerativeAI(
            model="gemini-1.5-flash",
            google_api_key=settings.GEMINI_API_KEY,
            temperature=0.1,
        )
        prompt = build_prompt(state["patient_data"])
        response = await llm.ainvoke(prompt)
        result = extract_json(response.content)
        return {**state, "risk_result": result, "error": None, "model_used": "gemini"}
    except Exception as e:
        return {**state, "error": str(e), "model_used": ""}


async def huggingface_node(state: AgentState) -> AgentState:
    """Fallback: HuggingFace text generation."""
    if not settings.HF_TOKEN or settings.HF_TOKEN == "your_huggingface_token_here":
        # Fall through to rule-based
        result = rule_based_fallback(state["patient_data"])
        return {**state, "risk_result": result, "error": None, "model_used": "rule_based"}

    try:
        from langchain_huggingface import HuggingFaceEndpoint
        llm = HuggingFaceEndpoint(
            repo_id="mistralai/Mistral-7B-Instruct-v0.2",
            huggingfacehub_api_token=settings.HF_TOKEN,
            temperature=0.1,
            max_new_tokens=512,
        )
        prompt = build_prompt(state["patient_data"])
        response = await llm.ainvoke(prompt)
        result = extract_json(response)
        return {**state, "risk_result": result, "error": None, "model_used": "huggingface"}
    except Exception as e:
        # Last resort: rule-based
        result = rule_based_fallback(state["patient_data"])
        return {**state, "risk_result": result, "error": None, "model_used": "rule_based"}


def should_fallback(state: AgentState) -> str:
    if state.get("error") or not state.get("risk_result"):
        return "huggingface"
    return END


# ─── Build Graph ───────────────────────────────────────────────────────────────

def build_risk_graph():
    graph = StateGraph(AgentState)
    graph.add_node("gemini", gemini_node)
    graph.add_node("huggingface", huggingface_node)
    graph.set_entry_point("gemini")
    graph.add_conditional_edges("gemini", should_fallback, {
        "huggingface": "huggingface",
        END: END,
    })
    graph.add_edge("huggingface", END)
    return graph.compile()


risk_graph = build_risk_graph()


async def analyze_patient_risk(patient_data: dict) -> dict:
    """
    Main entry point.
    Returns a dict with risk_score, severity, confidence, factors,
    deterioration_prob, deterioration_timeline, ai_model_used.
    """
    initial_state: AgentState = {
        "patient_data": patient_data,
        "risk_result": None,
        "error": None,
        "model_used": "",
    }
    final_state = await risk_graph.ainvoke(initial_state)
    result = final_state.get("risk_result") or rule_based_fallback(patient_data)
    result["ai_model_used"] = final_state.get("model_used", "rule_based")
    return result

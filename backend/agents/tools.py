from langchain.tools import tool


@tool
def vitals_analyzer(heart_rate: float, spo2: float, temperature: float, blood_pressure: str) -> dict:
    """Analyze patient vitals and flag abnormalities."""
    flags = []
    score = 0

    if heart_rate > 120:
        flags.append("Tachycardia")
        score += 25
    elif heart_rate < 50:
        flags.append("Bradycardia")
        score += 20
    elif heart_rate > 100:
        flags.append("Mild Tachycardia")
        score += 10

    if spo2 < 90:
        flags.append("Critical Hypoxia")
        score += 30
    elif spo2 < 95:
        flags.append("Hypoxia")
        score += 15

    if temperature > 103:
        flags.append("High Fever")
        score += 15
    elif temperature < 95:
        flags.append("Hypothermia")
        score += 20

    try:
        parts = blood_pressure.split("/")
        systolic, diastolic = int(parts[0]), int(parts[1])
        if systolic > 180 or diastolic > 120:
            flags.append("Hypertensive Crisis")
            score += 25
        elif systolic < 90:
            flags.append("Hypotension")
            score += 20
    except Exception:
        pass

    return {"abnormalities": flags, "vitals_risk_score": min(score, 100)}


@tool
def symptom_classifier(symptoms_text: str) -> dict:
    """Classify symptoms into urgency category."""
    text = symptoms_text.lower()
    critical_kw = ["chest pain", "breathlessness", "unconscious", "stroke", "paralysis", "severe bleeding"]
    high_kw = ["difficulty breathing", "confusion", "coughing blood", "slurred speech"]
    moderate_kw = ["fever", "headache", "vomiting", "abdominal pain"]

    if any(kw in text for kw in critical_kw):
        return {"category": "CRITICAL", "urgency_score": 95}
    if any(kw in text for kw in high_kw):
        return {"category": "HIGH", "urgency_score": 70}
    if any(kw in text for kw in moderate_kw):
        return {"category": "MODERATE", "urgency_score": 45}
    return {"category": "LOW", "urgency_score": 20}


@tool
def deterioration_predictor(risk_score: float, heart_rate: float, spo2: float) -> dict:
    """Predict deterioration probability over next 2 hours."""
    base = risk_score * 0.4
    trend = 1.0
    if heart_rate > 110 or spo2 < 93:
        trend = 1.3
    timeline = [
        {"time_label": "Now", "probability": round(base, 1)},
        {"time_label": "+30m", "probability": round(min(base * 1.1 * trend, 100), 1)},
        {"time_label": "+1h", "probability": round(min(base * 1.2 * trend, 100), 1)},
        {"time_label": "+1.5h", "probability": round(min(base * 1.3 * trend, 100), 1)},
        {"time_label": "+2h", "probability": round(min(base * 1.45 * trend, 100), 1)},
    ]
    return {
        "deterioration_prob": timeline[-1]["probability"],
        "timeline": timeline,
    }

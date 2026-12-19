from typing import Any

from app.schemas import VitalsIn


# heuristics only - not real qsofa/news etc
def severity_override_flags(
    vitals: VitalsIn,
    chief_complaint: str,
    red_flags: list[str],
) -> dict[str, Any]:
    triggers: list[str] = []
    cc = chief_complaint.lower()

    if vitals.spo2 is not None and vitals.spo2 < 90:
        triggers.append("critical_hypoxemia")
    if vitals.sbp is not None and vitals.sbp < 80:
        triggers.append("severe_hypotension")
    if vitals.heart_rate is not None and vitals.heart_rate >= 140:
        triggers.append("severe_tachycardia")

    sepsis_like = {"fever_or_hypothermia", "tachycardia_hr_ge_120", "tachypnea_rr_ge_22"}
    if len(sepsis_like.intersection(set(red_flags))) >= 2:
        triggers.append("possible_sepsis_pattern")

    if any(k in cc for k in ("stemi", "code", "unresponsive", "gcs", "stroke", "anaphylaxis")):
        triggers.append("high_risk_presentation_keyword")

    # stroke is often described by its signs rather than named
    if any(k in cc for k in ("slurred speech", "facial droop", "arm weakness", "one-sided weakness")):
        triggers.append("possible_stroke_signs")

    should_escalate = len(triggers) > 0
    suggested_floor_esi = 2 if should_escalate else None
    return {
        "should_escalate": should_escalate,
        "triggers": triggers,
        "suggested_floor_esi": suggested_floor_esi,
    }

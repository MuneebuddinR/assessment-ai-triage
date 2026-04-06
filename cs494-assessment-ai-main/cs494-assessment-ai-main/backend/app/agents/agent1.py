import json
from typing import Any

from app.agents.llm import get_chat_model, invoke_text
from app.schemas import IntakeRequest, PatientProfileOut
from app.tools.drugs import check_drug_interactions
from app.tools.vitals import interpret_vitals


def _mock_profile(intake: IntakeRequest, vit: dict[str, Any], drugs: dict[str, Any]) -> dict[str, Any]:
    flags = vit.get("flags") or []
    # nudge score up for bad vitals / drug hits
    base = 35.0 + min(40.0, len(flags) * 12.0)
    if drugs.get("interaction_flags"):
        base += 15.0
    cc = intake.chief_complaint.lower()
    differential: list[str] = []
    if any(k in cc for k in ("chest", "sob", "shortness", "palpitation")):
        differential.extend(["Acute coronary syndrome", "Pulmonary embolism", "Costochondritis"])
    if any(k in cc for k in ("fever", "sepsis", "infection")):
        differential.extend(["Sepsis", "Localized bacterial infection"])
    if any(k in cc for k in ("headache", "stroke", "weakness", "numbness")):
        differential.extend(["Stroke/TIA", "Migraine"])
    if any(k in cc for k in ("abdomen", "belly", "vomit", "gi")):
        differential.extend(["Appendicitis", "Gastroenteritis", "Biliary colic"])
    if not differential:
        differential = ["Undifferentiated complaint — broaden workup"]

    red_flags = list(flags)
    if vit.get("risk_tier") == "high":
        red_flags.append("vitals_concerning_for_hemodynamic_or_respiratory_compromise")

    profile = PatientProfileOut(
        urgency_score=min(100.0, base),
        differential_diagnoses=differential[:6],
        red_flags=red_flags[:10],
        vitals_interpretation=vit,
        drug_interaction_summary=drugs,
        reflection_notes="Mock mode: reviewed vitals flags and drug interaction tool output for omissions.",
    )
    return profile.model_dump()


def run_agent1(intake: IntakeRequest) -> dict[str, Any]:
    # tools first, then llm (or mock)
    vit = interpret_vitals(intake.vitals)
    drugs = check_drug_interactions(intake.medications)
    llm = get_chat_model()

    if llm is None:
        return _mock_profile(intake, vit, drugs)

    system = """You are Agent 1 (Patient Intake & Assessment) for an ED triage decision support demo.
You receive tool outputs (vitals interpretation JSON, drug interaction JSON) and the intake form.
Return ONLY valid JSON matching this schema:
{
  "urgency_score": number 0-100,
  "differential_diagnoses": string[],
  "red_flags": string[],
  "vitals_interpretation": object (echo/summarize the provided vitals JSON),
  "drug_interaction_summary": object (echo/summarize the provided drug JSON),
  "reflection_notes": string (brief red-flag omission check)
}
Do not include markdown fences."""

    user = json.dumps(
        {
            "intake": intake.model_dump(),
            "vitals_interpretation_tool": vit,
            "drug_interaction_tool": drugs,
        },
        indent=2,
    )
    raw = invoke_text(system, user)
    try:
        # grab json if the model wrapped it in junk
        start = raw.find("{")
        end = raw.rfind("}") + 1
        data = json.loads(raw[start:end])
        # trust tools over whatever the model said for vitals/drugs
        validated = PatientProfileOut.model_validate(
            {
                **data,
                "vitals_interpretation": vit,
                "drug_interaction_summary": drugs,
            }
        )
        return validated.model_dump()
    except Exception:
        return _mock_profile(intake, vit, drugs)

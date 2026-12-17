import json
from typing import Any

from app.agents.llm import get_chat_model, invoke_text
from app.schemas import IntakeRequest, RecommendationOut
from app.tools.citations import format_ama_citations
from app.tools.plausibility import check_workup_plausibility
from app.tools.severity import severity_override_flags


def _evidence_for_citations(evidence_packet: dict[str, Any]) -> list[dict[str, Any]]:
    chunks = evidence_packet.get("chunks") or []
    out = []
    for c in chunks:
        if isinstance(c, dict):
            # fields for ama-style citation lines
            out.append(
                {
                    "source": c.get("source"),
                    "year": c.get("year"),
                    "specialty": c.get("specialty"),
                }
            )
    return out


def _mock_recommendation(
    intake: IntakeRequest,
    profile: dict[str, Any],
    evidence: dict[str, Any],
    sev: dict[str, Any],
    plaus: dict[str, Any],
    citations: list[str],
) -> dict[str, Any]:
    esi = 3
    if sev.get("suggested_floor_esi"):
        esi = min(esi, int(sev["suggested_floor_esi"]))
    if (profile.get("urgency_score") or 0) >= 75:
        esi = min(esi, 2)
    if (profile.get("urgency_score") or 0) < 30:
        esi = max(esi, 4)

    workup = ["CBC", "Basic metabolic panel", "ECG if cardiopulmonary symptoms"]
    cc = intake.chief_complaint.lower()
    if "chest" in cc:
        workup = ["ECG", "Troponin serial testing", "CXR", "IV access", "Aspirin if no contraindication"]
    if "stroke" in cc or "weakness" in cc:
        workup = ["Non-contrast CT head", "Glucose", "Coagulation studies as indicated", "Stroke team activation"]
    if "sepsis" in cc or "fever" in cc:
        workup = ["Lactate", "Blood cultures", "Broad-spectrum antibiotics per protocol", "Fluid bolus if hypotensive"]

    rec = RecommendationOut(
        esi_level=esi,
        disposition="ED stretcher with monitoring per acuity" if esi <= 2 else "Standard ED bed",
        suggested_workup=workup,
        rationale="Mock synthesis: combined urgency score, vitals flags, and seeded guideline excerpts.",
        inline_citations=citations[:5],
        critique_rounds=[
            "Critique: Could this be a STEMI masquerading as GI distress? Consider ECG/troponin if any cardiopulmonary features.",
            "Revision: Maintain broader cardiac rule-out when risk factors or vitals are borderline.",
        ],
        plausibility_check=plaus,
        severity_override=sev,
        final_revision_notes="Mock adversarial loop applied (2 rounds).",
    )
    return rec.model_dump()


def run_agent3(
    intake: IntakeRequest,
    patient_profile: dict[str, Any],
    evidence_packet: dict[str, Any],
) -> dict[str, Any]:
    # tools + citation lines, then llm (or mock)
    sev = severity_override_flags(
        intake.vitals,
        intake.chief_complaint,
        patient_profile.get("red_flags") or [],
    )
    chunk_dicts = evidence_packet.get("chunks") or []
    citation_lines = format_ama_citations(
        [
            {
                "source": c.get("source"),
                "year": c.get("year"),
                "specialty": c.get("specialty"),
            }
            for c in chunk_dicts
            if isinstance(c, dict)
        ]
    )

    draft_workup = ["ECG", "Troponin", "CBC", "BMP"]
    plaus = check_workup_plausibility(
        patient_profile.get("differential_diagnoses") or [],
        draft_workup,
    )

    llm = get_chat_model()
    if llm is None:
        return _mock_recommendation(intake, patient_profile, evidence_packet, sev, plaus, citation_lines)

    system = """You are Agent 3 (Recommendation Synthesis & Critique) for ED triage support (non-diagnostic assistant).
Given patient intake, profile JSON, evidence JSON, severity_override JSON, and plausibility JSON:
1) Draft ESI level (1-5), disposition, workup, rationale with cautious language.
2) Then perform two short adversarial critiques (what could be dangerously wrong).
3) Revise recommendation accordingly.

Return ONLY JSON:
{
  "esi_level": 1-5,
  "disposition": string,
  "suggested_workup": string[],
  "rationale": string,
  "inline_citations": string[] (use provided AMA lines in order when possible),
  "critique_rounds": string[] (2 entries),
  "plausibility_check": object,
  "severity_override": object,
  "final_revision_notes": string
}
Use "may warrant" / "consider" phrasing — you are not replacing clinician judgment."""

    user = json.dumps(
        {
            "intake": intake.model_dump(),
            "patient_profile": patient_profile,
            "evidence_packet": evidence_packet,
            "severity_override_tool": sev,
            "plausibility_tool": plaus,
            "ama_citation_lines": citation_lines,
            "draft_workup_for_plausibility": draft_workup,
        },
        indent=2,
    )
    raw = invoke_text(system, user)
    try:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        data = json.loads(raw[start:end])
        rec = RecommendationOut.model_validate(
            {
                **data,
                "plausibility_check": plaus,
                "severity_override": sev,
            }
        )
        if not rec.inline_citations and citation_lines:
            rec = rec.model_copy(update={"inline_citations": citation_lines[:5]})
        # plausibility check on the llm's workup list
        plaus_final = check_workup_plausibility(
            patient_profile.get("differential_diagnoses") or [],
            rec.suggested_workup,
        )
        rec = rec.model_copy(update={"plausibility_check": plaus_final})
        return rec.model_dump()
    except Exception:
        return _mock_recommendation(intake, patient_profile, evidence_packet, sev, plaus, citation_lines)

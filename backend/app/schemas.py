from typing import Any

from pydantic import BaseModel, Field


# vitals fields from the form
class VitalsIn(BaseModel):
    heart_rate: int | None = Field(None, ge=0, description="bpm")
    sbp: int | None = Field(None, ge=0, description="Systolic BP mmHg")
    dbp: int | None = Field(None, ge=0, description="Diastolic BP mmHg")
    spo2: float | None = Field(None, ge=0, le=100)
    temp_c: float | None = None
    rr: int | None = Field(None, ge=0, description="Respiratory rate")


# optional age/sex for prompts
class DemographicsIn(BaseModel):
    age: int | None = Field(None, ge=0, le=130)
    sex: str | None = Field(None, description="e.g. M, F, other")


# json body for post /api/assess
class IntakeRequest(BaseModel):
    chief_complaint: str = Field(..., min_length=1)
    vitals: VitalsIn = Field(default_factory=VitalsIn)
    history: str = ""
    medications: list[str] = Field(default_factory=list)
    demographics: DemographicsIn = Field(default_factory=DemographicsIn)


# shapes the orchestrator validates

# agent 1 output
class PatientProfileOut(BaseModel):
    urgency_score: float = Field(..., ge=0, le=100)
    differential_diagnoses: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)
    vitals_interpretation: dict[str, Any] = Field(default_factory=dict)
    drug_interaction_summary: dict[str, Any] = Field(default_factory=dict)
    reflection_notes: str = ""


# one rag hit for agent 2 / ui
class EvidenceChunkOut(BaseModel):
    content: str
    source: str
    year: int | None = None
    specialty: str | None = None
    evidence_level: str | None = None
    similarity: float | None = None


# agent 2 bundle for agent 3
class EvidencePacketOut(BaseModel):
    chunks: list[EvidenceChunkOut] = Field(default_factory=list)
    reformulation_attempts: int = 0
    low_confidence: bool = False
    web_supplements: list[dict[str, Any]] = Field(default_factory=list)


# agent 3 triage suggestion (not real dx)
class RecommendationOut(BaseModel):
    esi_level: int = Field(..., ge=1, le=5)
    disposition: str = ""
    suggested_workup: list[str] = Field(default_factory=list)
    rationale: str = ""
    inline_citations: list[str] = Field(default_factory=list)
    critique_rounds: list[str] = Field(default_factory=list)
    plausibility_check: dict[str, Any] = Field(default_factory=dict)
    severity_override: dict[str, Any] = Field(default_factory=dict)
    final_revision_notes: str = ""


# what we send back to the frontend
class AssessResponse(BaseModel):
    patient_profile: dict[str, Any]
    evidence_packet: dict[str, Any]
    recommendation: dict[str, Any]
    orchestration_meta: dict[str, Any] = Field(default_factory=dict)

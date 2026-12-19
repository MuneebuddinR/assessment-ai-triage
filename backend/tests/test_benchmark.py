"""Deterministic benchmark: no LLM, no API keys, no network.

Checks retrieval (does the right guideline come back?) and the rule-based
triage path. It measures the pipeline's deterministic behavior on a small
synthetic set; it is not a measure of clinical accuracy.
"""

import os
import tempfile

import pytest

# environment variables override backend/.env, so a local key is never used
os.environ.update(
    USE_MOCK_LLM="true",
    ANTHROPIC_API_KEY="",
    OPENAI_API_KEY="",
    TAVILY_API_KEY="",
    CHROMA_PATH=tempfile.mkdtemp(prefix="bench-chroma-"),
    ANONYMIZED_TELEMETRY="False",
)

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.rag.store import lexical_search, retrieve_guidelines  # noqa: E402

client = TestClient(app)

# (presentation, guideline that must be in the top 3)
RETRIEVAL_CASES = [
    ("crushing chest pain radiating to the left arm", "chest_001"),
    ("fever, low blood pressure, suspected sepsis", "sepsis_001"),
    ("sudden facial droop and slurred speech, possible stroke", "stroke_001"),
    ("6 week old infant with fever", "ped_001"),
    ("severe shortness of breath, SpO2 84 on room air", "resp_001"),
    ("black stools and dizziness while on anticoagulation", "gi_001"),
    ("cough, night sweats, concern for tuberculosis", "cdc_resp_001"),
    ("pleuritic pain after long flight, possible pulmonary embolism", "pe_001"),
    ("patient actively seizing and needs intubation", "esi_001"),
    ("confused and lethargic with severe pain", "esi_002"),
]

# (name, request body, allowed ESI levels, workup item that must be suggested)
TRIAGE_CASES = [
    ("acs_shock", {"chief_complaint": "Chest pain radiating to jaw",
                   "vitals": {"heart_rate": 118, "sbp": 78, "spo2": 93}}, {1, 2}, "troponin"),
    ("stroke_symptoms", {"chief_complaint": "Sudden right arm weakness and slurred speech",
                         "vitals": {"heart_rate": 84, "sbp": 162, "spo2": 98}}, {1, 2}, "ct head"),
    ("sepsis", {"chief_complaint": "Fever and chills",
                "vitals": {"heart_rate": 126, "sbp": 92, "temp_c": 39.4, "rr": 26}}, {1, 2}, "lactate"),
    ("hypoxia", {"chief_complaint": "Shortness of breath",
                 "vitals": {"spo2": 82, "rr": 30}}, {1, 2}, "ecg"),
    ("minor_ankle", {"chief_complaint": "Twisted ankle yesterday",
                     "vitals": {"heart_rate": 72, "sbp": 122, "spo2": 99, "temp_c": 36.8, "rr": 14}},
     {3, 4, 5}, "cbc"),
]


@pytest.mark.parametrize("query,expected", RETRIEVAL_CASES, ids=[c[1] for c in RETRIEVAL_CASES])
def test_retrieval_top3(query, expected):
    assert expected in [hit["id"] for hit in retrieve_guidelines(query, n_results=3)]


def test_lexical_search_ignores_unrelated_text():
    assert lexical_search("quarterly marketing spreadsheet") == []


def test_retrieval_is_repeatable():
    query = "chest pain and shortness of breath"
    assert retrieve_guidelines(query) == retrieve_guidelines(query)


@pytest.mark.parametrize("name,body,levels,workup", TRIAGE_CASES, ids=[c[0] for c in TRIAGE_CASES])
def test_triage(name, body, levels, workup):
    response = client.post("/api/assess", json=body)
    assert response.status_code == 200
    result = response.json()
    recommendation = result["recommendation"]
    assert recommendation["esi_level"] in levels
    assert workup in " ".join(recommendation["suggested_workup"]).lower()
    assert recommendation["inline_citations"]


def test_low_confidence_is_reported_and_query_reformulated():
    response = client.post("/api/assess", json={"chief_complaint": "zzz qqq"})
    packet = response.json()["evidence_packet"]
    assert packet["low_confidence"] is True
    assert packet["reformulation_attempts"] == 1


def test_major_drug_interaction_is_flagged():
    body = {"chief_complaint": "Nosebleed", "medications": ["Warfarin", "Aspirin"]}
    profile = client.post("/api/assess", json=body).json()["patient_profile"]
    assert profile["drug_interaction_summary"]["interaction_flags"]


def test_empty_complaint_is_rejected():
    assert client.post("/api/assess", json={"chief_complaint": ""}).status_code == 422

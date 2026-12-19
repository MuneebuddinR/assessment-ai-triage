import json
from typing import Any

import httpx

from app.agents.llm import get_chat_model, invoke_text
from app.config import settings
from app.rag.store import filter_by_metadata, retrieve_guidelines
from app.schemas import EvidenceChunkOut, EvidencePacketOut


def _tavily_search(query: str) -> list[dict[str, Any]]:
    # optional live web snippets for agent2
    if not settings.tavily_api_key:
        return []
    try:
        with httpx.Client(timeout=15.0) as client:
            r = client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": settings.tavily_api_key,
                    "query": query,
                    "search_depth": "basic",
                    "max_results": 3,
                },
            )
            r.raise_for_status()
            data = r.json()
            results = data.get("results") or []
            # keep tavily blurbs short
            return [
                {"title": x.get("title"), "url": x.get("url"), "content": (x.get("content") or "")[:500]}
                for x in results
            ]
    except Exception:
        return []


def _chunks_to_packet(
    raw: list[dict[str, Any]],
    reformulations: int,
    web: list[dict[str, Any]],
    low_confidence: bool,
) -> dict[str, Any]:
    chunks: list[EvidenceChunkOut] = []
    for c in raw:
        meta = c.get("metadata") or {}
        # each chroma row -> chunk with source, year, specialty, level, similarity
        chunks.append(
            EvidenceChunkOut(
                content=c.get("content") or "",
                source=str(meta.get("source", "unknown")),
                year=meta.get("year"),
                specialty=str(meta.get("specialty")) if meta.get("specialty") else None,
                evidence_level=str(meta.get("evidence_level")) if meta.get("evidence_level") else None,
                similarity=c.get("similarity"),
            )
        )
    packet = EvidencePacketOut(
        chunks=chunks,
        reformulation_attempts=reformulations,
        low_confidence=low_confidence,
        web_supplements=web,
    )
    return packet.model_dump()


def run_agent2(patient_profile: dict[str, Any], intake_summary: str) -> dict[str, Any]:
    # build search string from case + agent1 differentials
    diff = patient_profile.get("differential_diagnoses") or []
    q = f"{intake_summary} Differentials: {', '.join(diff)}. Emergency department triage guidelines."

    retrieved = retrieve_guidelines(q, n_results=6)
    reformulations = 0
    sims = [r.get("similarity") or 0.0 for r in retrieved]
    # if top hits suck, query again with more keywords. confidence is judged on the
    # first query only: the added keywords match guidelines whatever the patient has
    low_confidence = (max(sims) if sims else 0) < 0.45
    if low_confidence:
        q2 = q + " Expand acronyms ACS PE STEMI sepsis stroke pediatric dosing."
        retrieved = retrieve_guidelines(q2, n_results=6)
        reformulations = 1

    filtered = retrieved
    if "chest" in intake_summary.lower():
        em = filter_by_metadata(retrieved, specialty="emergency_medicine")
        card = filter_by_metadata(retrieved, specialty="cardiology")
        merged = {c["id"]: c for c in em + card}
        if merged:
            filtered = list(merged.values())[:6]

    web = _tavily_search(q[:240])

    llm = get_chat_model()
    if llm is None:
        return _chunks_to_packet(filtered, reformulations, web, low_confidence)

    system = """You are Agent 2 (Clinical Knowledge Retrieval). You receive retrieved chunks (JSON) and optional web results.
Summarize into ranked evidence; return ONLY JSON:
{
  "chunks": [ { "content", "source", "year", "specialty", "evidence_level", "similarity" } ],
  "reformulation_attempts": number,
  "low_confidence": boolean,
  "web_supplements": object[]
}
Preserve the best chunks; you may lightly trim content for brevity."""

    user = json.dumps(
        {"retrieved_chunks": filtered, "web_supplements": web, "reformulation_attempts": reformulations},
        indent=2,
    )
    raw = invoke_text(system, user)
    try:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        data = json.loads(raw[start:end])
        packet = EvidencePacketOut.model_validate(
            {
                **data,
                "reformulation_attempts": reformulations,
                "low_confidence": low_confidence,
            }
        )
        return packet.model_dump()
    except Exception:
        return _chunks_to_packet(filtered, reformulations, web, low_confidence)

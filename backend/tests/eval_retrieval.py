"""Retrieval evaluation on held-out queries: python -m tests.eval_retrieval

These queries were written after the retrieval code and were not used to tune it.
Each has one relevant guideline. No LLM, API keys or network.
"""

import os
import tempfile

os.environ.update(
    USE_MOCK_LLM="true",
    ANTHROPIC_API_KEY="",
    OPENAI_API_KEY="",
    TAVILY_API_KEY="",
    CHROMA_PATH=tempfile.mkdtemp(prefix="eval-chroma-"),
    ANONYMIZED_TELEMETRY="False",
)

from app.rag.store import ensure_collection, lexical_search, retrieve_guidelines  # noqa: E402

CASES = [
    ("man clutching his chest and sweating, worried about a heart attack", "chest_001"),
    ("need a troponin and ECG workup for pressure behind the sternum", "chest_001"),
    ("high lactate and hypotension with a likely urinary infection", "sepsis_001"),
    ("when to draw blood cultures before starting antibiotics", "sepsis_001"),
    ("woman cannot move her left side, last seen normal two hours ago", "stroke_001"),
    ("which CT to order for new neurological deficits", "stroke_001"),
    ("two month old baby who feels hot", "ped_001"),
    ("toddler with a high temperature", "ped_001"),
    ("patient turning blue and gasping for air", "resp_001"),
    ("oxygen saturation is dropping, when to escalate the airway", "resp_001"),
    ("vomiting blood while on warfarin", "gi_001"),
    ("tarry stool and low hemoglobin", "gi_001"),
    ("isolation room for a suspected airborne infection", "cdc_resp_001"),
    ("coughing up blood with weight loss, which precautions", "cdc_resp_001"),
    ("calf swelling then sudden breathlessness", "pe_001"),
    ("is a D-dimer enough to rule out a clot in the lung", "pe_001"),
    ("who needs immediate life-saving intervention on arrival", "esi_001"),
    ("unresponsive and not protecting the airway, what acuity level", "esi_001"),
    ("disoriented high-risk walk-in, what triage level", "esi_002"),
    ("severe distress needing several resources, which acuity", "esi_002"),
]


def hash_vector_only(query: str, k: int) -> list[str]:
    return ensure_collection().query(query_texts=[query], n_results=k)["ids"][0]


METHODS = {
    "vector only (offline hash fallback)": hash_vector_only,
    "lexical only": lambda q, k: [h["id"] for h in lexical_search(q)[:k]],
    "hybrid": lambda q, k: [h["id"] for h in retrieve_guidelines(q, n_results=k)],
}


def evaluate(search) -> dict[str, float]:
    ranks = []
    for query, relevant in CASES:
        ids = search(query, 10)
        ranks.append(ids.index(relevant) + 1 if relevant in ids else None)
    n = len(CASES)
    return {
        "precision@1": sum(r == 1 for r in ranks) / n,
        "recall@3": sum(r is not None and r <= 3 for r in ranks) / n,
        "mrr": sum(1 / r for r in ranks if r) / n,
    }


if __name__ == "__main__":
    print(f"{len(CASES)} queries, 10 guidelines")
    for name, search in METHODS.items():
        print(name, {k: round(v, 3) for k, v in evaluate(search).items()})

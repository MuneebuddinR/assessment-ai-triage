import json
import os
from pathlib import Path
from typing import Any

import chromadb
from chromadb.utils import embedding_functions

from app.config import settings
from app.rag.local_embed import DeterministicHashEmbeddingFunction


def _corpus_path() -> Path:
    return Path(__file__).resolve().parent / "corpus.json"


def _embedding_fn():
    # openai embeds if key set, else cheap hash vectors (no download)
    if settings.openai_api_key:
        return embedding_functions.OpenAIEmbeddingFunction(
            api_key=settings.openai_api_key,
            model_name="text-embedding-3-small",
        )
    return DeterministicHashEmbeddingFunction()


def ensure_collection() -> Any:
    os.makedirs(settings.chroma_path, exist_ok=True)
    client = chromadb.PersistentClient(path=settings.chroma_path)
    emb = _embedding_fn()
    coll = client.get_or_create_collection(
        name="clinical_guidelines",
        embedding_function=emb,
        metadata={"description": "Assessment AI demo corpus"},
    )
    if coll.count() == 0:
        data = json.loads(_corpus_path().read_text(encoding="utf-8"))
        ids = [d["id"] for d in data]
        documents = [d["text"] for d in data]
        metadatas = []
        for d in data:
            md = dict(d["metadata"])
            # chroma only likes simple scalar meta
            metadatas.append({k: v for k, v in md.items() if v is not None})
        coll.add(ids=ids, documents=documents, metadatas=metadatas)
    return coll


def filter_by_metadata(
    chunks: list[dict[str, Any]],
    specialty: str | None = None,
    min_year: int | None = None,
    evidence_level: str | None = None,
) -> list[dict[str, Any]]:
    out = []
    for c in chunks:
        # drop row if specialty/year/level doesnt match filters
        meta = c.get("metadata") or {}
        if specialty and str(meta.get("specialty", "")).lower() != specialty.lower():
            continue
        if min_year is not None:
            y = meta.get("year")
            if y is not None and int(y) < min_year:
                continue
        if evidence_level and str(meta.get("evidence_level", "")).lower() != evidence_level.lower():
            continue
        out.append(c)
    return out


def retrieve_guidelines(
    query: str,
    n_results: int = 5,
    metadata_where: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    coll = ensure_collection()
    kwargs: dict[str, Any] = {"query_texts": [query], "n_results": n_results}
    if metadata_where:
        kwargs["where"] = metadata_where
    res = coll.query(**kwargs)
    out: list[dict[str, Any]] = []
    ids = res.get("ids", [[]])[0]
    docs = res.get("documents", [[]])[0]
    metas = res.get("metadatas", [[]])[0]
    dists = res.get("distances", [[]])[0] if res.get("distances") else [0.0] * len(ids)
    for i, doc_id in enumerate(ids):
        meta = dict(metas[i]) if metas and i < len(metas) else {}
        # turn distance into a fake 0-1 similarity for ui / agent2
        dist = float(dists[i]) if dists and i < len(dists) else 0.0
        similarity = max(0.0, 1.0 - dist / 2.0)
        out.append(
            {
                "id": doc_id,
                "content": docs[i] if docs else "",
                "metadata": meta,
                "similarity": round(similarity, 4),
            }
        )
    return out

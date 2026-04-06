"""fake embeddings from hashing when there's no openai key."""

from __future__ import annotations

import hashlib
from typing import cast

from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

_DIM = 384


class DeterministicHashEmbeddingFunction(EmbeddingFunction[Documents]):  # type: ignore[misc]
    @staticmethod
    def name() -> str:
        return "assessment_ai_hash_v1"

    def __call__(self, input: Documents) -> Embeddings:
        texts: list[str]
        if isinstance(input, str):
            texts = [input]
        else:
            texts = list(input)
        return cast(Embeddings, [self._embed_one(t) for t in texts])

    def _embed_one(self, text: str) -> list[float]:
        out: list[float] = []
        buf = text.encode("utf-8")
        # expand sha bytes into a 384-dim vector
        while len(out) < _DIM:
            buf = hashlib.sha256(buf).digest()
            for i in range(0, 32, 4):
                w = int.from_bytes(buf[i : i + 4], "little")
                out.append((w % 20000) / 10000.0 - 1.0)
        return out[:_DIM]

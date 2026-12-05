"""In-memory PDF chunk corpus used by LLM tools (one load per ask)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np

EmbedQuery = Callable[[str], list[float]]


@dataclass
class PdfCorpus:
    """Chunks of the user's attached PDFs plus cosine search over their embeddings."""

    chunks: list[dict[str, Any]]
    filename_by_id: dict[str, str]
    embed_query: EmbedQuery
    _unit_vectors: np.ndarray
    _touched: dict[str, dict[str, Any]] = field(default_factory=dict)

    def chunk_by_id(self, chunk_id: str) -> dict[str, Any] | None:
        for chunk in self.chunks:
            if chunk["id"] == chunk_id:
                return chunk
        return None

    def search(self, query: str, *, top_k: int) -> list[dict[str, Any]]:
        """Return the top_k chunks by cosine similarity and mark them as used."""
        if not self.chunks or not query.strip():
            return []
        query_vector = np.asarray(self.embed_query(query), dtype=np.float32)
        norm = float(np.linalg.norm(query_vector)) or 1.0
        scores = self._unit_vectors @ (query_vector / norm)
        order = np.argsort(-scores)[: max(1, top_k)]
        hits = [{**self.chunks[i], "score": float(scores[i])} for i in order]
        self.touch(hits)
        return hits

    def touch(self, chunks: list[dict[str, Any]]) -> None:
        """Record chunks that were shown to the model (drives citations)."""
        for chunk in chunks:
            self._touched.setdefault(chunk["id"], chunk)

    def touched_chunks(self) -> list[dict[str, Any]]:
        return list(self._touched.values())


def build_pdf_corpus(
    chunks: list[dict[str, Any]],
    *,
    filename_by_id: dict[str, str],
    embed_query: EmbedQuery,
) -> PdfCorpus:
    """Strip embeddings from chunk dicts and keep unit-normalized vectors for search."""
    if chunks:
        matrix = np.asarray([c["embedding"] for c in chunks], dtype=np.float32)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        unit_vectors = matrix / norms
    else:
        unit_vectors = np.zeros((0, 0), dtype=np.float32)
    slim_chunks = [
        {key: value for key, value in chunk.items() if key != "embedding"}
        for chunk in chunks
    ]
    return PdfCorpus(
        chunks=slim_chunks,
        filename_by_id=dict(filename_by_id),
        embed_query=embed_query,
        _unit_vectors=unit_vectors,
    )

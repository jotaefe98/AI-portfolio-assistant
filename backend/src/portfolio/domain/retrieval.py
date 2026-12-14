"""Hybrid retrieval: rank chunks by meaning and by keywords, then fuse the two rankings."""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

# The usual RRF constant. Larger values flatten the gap between top and lower ranks.
RRF_K = 60


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    id: UUID
    document_id: UUID
    document_title: str
    source: str
    content: str
    # The document's kind (career, project, job_ad, company); empty when unknown.
    document_kind: str = ""


@dataclass(frozen=True, slots=True)
class RankedChunk:
    chunk: RetrievedChunk
    score: float


def reciprocal_rank_fusion(
    rankings: Sequence[Sequence[RetrievedChunk]], k: int = RRF_K
) -> list[RankedChunk]:
    """score(chunk) = sum over rankings of 1 / (k + rank), rank starting at 1.

    Only ranks are used, so the two searches' scores (cosine distance, ts_rank) never need
    to be put on the same scale. A chunk found by both searches rises to the top.
    Ties keep the order in which chunks were first seen, so results are deterministic.
    """
    scores: dict[UUID, float] = {}
    chunks: dict[UUID, RetrievedChunk] = {}
    for ranking in rankings:
        for rank, chunk in enumerate(ranking, start=1):
            scores[chunk.id] = scores.get(chunk.id, 0.0) + 1.0 / (k + rank)
            chunks.setdefault(chunk.id, chunk)
    order = sorted(scores, key=lambda chunk_id: scores[chunk_id], reverse=True)
    return [RankedChunk(chunks[chunk_id], scores[chunk_id]) for chunk_id in order]


@dataclass(frozen=True, slots=True)
class RetrievalResult:
    """The fused ranking, plus the two rankings it came from (for evaluation and debugging)."""

    chunks: tuple[RankedChunk, ...]
    by_meaning: tuple[RetrievedChunk, ...]
    by_keywords: tuple[RetrievedChunk, ...]

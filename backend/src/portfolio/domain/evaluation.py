"""Retrieval evaluation: does the right chunk come back for a known question, and how high?"""

from collections.abc import Sequence
from dataclasses import dataclass

from portfolio.domain.retrieval import RetrievedChunk

# A case passes if a matching chunk is among this many top results.
HIT_AT = 5


@dataclass(frozen=True, slots=True)
class EvalCase:
    question: str
    source: str  # the document the answer is in
    contains: str  # a phrase the right chunk contains

    def rank_in(self, ranking: Sequence[RetrievedChunk]) -> int | None:
        """1-based position of the first matching chunk, or None if absent."""
        for position, chunk in enumerate(ranking, start=1):
            if chunk.source == self.source and self.contains.lower() in chunk.content.lower():
                return position
        return None

    def is_hit(self, ranking: Sequence[RetrievedChunk], at: int = HIT_AT) -> bool:
        rank = self.rank_in(ranking)
        return rank is not None and rank <= at


@dataclass(frozen=True, slots=True)
class CaseResult:
    """Rank of the right chunk per search mode (None: not found)."""

    case: EvalCase
    hybrid: int | None
    meaning_only: int | None
    keywords_only: int | None


@dataclass(frozen=True, slots=True)
class EvalReport:
    results: tuple[CaseResult, ...]

    def hit_rate(self, mode: str, at: int = HIT_AT) -> float:
        """Share of cases whose right chunk ranks within `at`, for mode hybrid, meaning_only
        or keywords_only."""
        if not self.results:
            return 0.0
        ranks: list[int | None] = [getattr(result, mode) for result in self.results]
        return sum(rank is not None and rank <= at for rank in ranks) / len(ranks)

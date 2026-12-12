"""Use case: run the retrieval eval set and report hit rates per search mode."""

from collections.abc import Sequence

from portfolio.application.retrieve import RetrieveChunks
from portfolio.domain.evaluation import HIT_AT, CaseResult, EvalCase, EvalReport
from portfolio.domain.model_usage import CallContext
from portfolio.domain.tenancy import TenantScope


class EvaluateRetrieval:
    def __init__(self, retrieve: RetrieveChunks) -> None:
        self._retrieve = retrieve

    async def execute(self, cases: Sequence[EvalCase], scope: TenantScope) -> EvalReport:
        """Asks every question as `scope`, like a user of that tenant would."""
        results = []
        for case in cases:
            result = await self._retrieve.execute(
                scope, case.question, CallContext(tenant_id=scope.tenant_id), top_n=HIT_AT
            )
            results.append(
                CaseResult(
                    case=case,
                    hybrid=case.rank_in([ranked.chunk for ranked in result.chunks]),
                    meaning_only=case.rank_in(result.by_meaning),
                    keywords_only=case.rank_in(result.by_keywords),
                )
            )
        return EvalReport(results=tuple(results))

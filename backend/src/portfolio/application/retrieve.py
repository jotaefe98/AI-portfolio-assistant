"""Use case: find the chunks that best answer a question, within the asker's tenant."""

import asyncio

from portfolio.application.model_gateway import ModelGateway
from portfolio.application.ports import ChunkSearch
from portfolio.domain.model_usage import CallContext, EmbeddingPurpose
from portfolio.domain.retrieval import RetrievalResult, reciprocal_rank_fusion
from portfolio.domain.tenancy import TenantScope

# How many candidates each search contributes, and how many fused chunks are kept.
CANDIDATES_PER_SEARCH = 20
DEFAULT_TOP_N = 6


class RetrieveChunks:
    def __init__(self, gateway: ModelGateway, search: ChunkSearch) -> None:
        self._gateway = gateway
        self._search = search

    async def execute(
        self,
        scope: TenantScope,
        question: str,
        context: CallContext,
        top_n: int = DEFAULT_TOP_N,
    ) -> RetrievalResult:
        if context.tenant_id != scope.tenant_id:
            raise ValueError("the call context must belong to the scoped tenant")
        embedding = await self._gateway.embed(context, (question,), EmbeddingPurpose.QUERY)
        by_meaning, by_keywords = await asyncio.gather(
            self._search.by_meaning(scope, embedding.vectors[0], CANDIDATES_PER_SEARCH),
            self._search.by_keywords(scope, question, CANDIDATES_PER_SEARCH),
        )
        fused = reciprocal_rank_fusion([by_meaning, by_keywords])
        return RetrievalResult(
            chunks=tuple(fused[:top_n]),
            by_meaning=tuple(by_meaning),
            by_keywords=tuple(by_keywords),
        )

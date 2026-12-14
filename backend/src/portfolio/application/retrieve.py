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
        follow_up: str | None = None,
    ) -> RetrievalResult:
        """Hybrid search for the question. With `follow_up` (the question plus the previous
        exchange), that text is searched too and all the rankings are fused, still with one
        embedding call."""
        if context.tenant_id != scope.tenant_id:
            raise ValueError("the call context must belong to the scoped tenant")
        texts = (question,) if follow_up is None else (question, follow_up)
        embedding = await self._gateway.embed(context, texts, EmbeddingPurpose.QUERY)
        rankings = await asyncio.gather(
            *(
                search
                for text, vector in zip(texts, embedding.vectors, strict=True)
                for search in (
                    self._search.by_meaning(scope, vector, CANDIDATES_PER_SEARCH),
                    self._search.by_keywords(scope, text, CANDIDATES_PER_SEARCH),
                )
            )
        )
        by_meaning, by_keywords = rankings[0], rankings[1]
        fused = reciprocal_rank_fusion(list(rankings))
        return RetrievalResult(
            chunks=tuple(fused[:top_n]),
            by_meaning=tuple(by_meaning),
            by_keywords=tuple(by_keywords),
        )

"""Outbound adapter: vector and full-text search over chunks, inside one tenant."""

from collections.abc import Sequence

from sqlalchemy import ColumnElement, Select, String, cast, func, or_, select
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import document_chunks, documents
from portfolio.adapters.outbound.db.tenant_transaction import tenant_transaction
from portfolio.domain.retrieval import RetrievedChunk
from portfolio.domain.tenancy import TenantScope


def _base(scope: TenantScope) -> Select[tuple[object, ...]]:
    """Chunks with their document, filtered to shared plus the tenant's own. Row-Level
    Security applies the same rule inside the database."""
    return (
        select(
            document_chunks.c.id,
            document_chunks.c.document_id,
            documents.c.title,
            documents.c.source,
            documents.c.kind,
            document_chunks.c.content,
        )
        .join(documents, documents.c.id == document_chunks.c.document_id)
        .where(
            or_(
                document_chunks.c.tenant_id.is_(None),
                document_chunks.c.tenant_id == scope.tenant_id,
            )
        )
    )


def _any_word(query: str) -> ColumnElement[object]:
    """A full-text query that matches ANY of the question's words, not all of them.

    Questions are written in natural language: requiring every word ("what", "did", a name)
    would find almost nothing. Stop words are dropped and words are stemmed ("pipelines"
    matches "pipeline"); ranking then favours chunks that match more of them.
    """
    all_words = cast(func.plainto_tsquery("english", query), String)
    return cast(func.replace(all_words, "&", "|"), TSQUERY)


class PostgresChunkSearch:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def by_meaning(
        self, scope: TenantScope, embedding: Sequence[float], limit: int
    ) -> list[RetrievedChunk]:
        distance = document_chunks.c.embedding.cosine_distance(list(embedding))
        query = _base(scope).order_by(distance, document_chunks.c.id).limit(limit)
        return await self._fetch(scope, query)

    async def by_keywords(self, scope: TenantScope, query: str, limit: int) -> list[RetrievedChunk]:
        words = _any_word(query)
        rank = func.ts_rank(document_chunks.c.search_vector, words)
        statement = (
            _base(scope)
            .where(document_chunks.c.search_vector.op("@@")(words))
            .order_by(rank.desc(), document_chunks.c.id)
            .limit(limit)
        )
        return await self._fetch(scope, statement)

    async def _fetch(
        self, scope: TenantScope, query: Select[tuple[object, ...]]
    ) -> list[RetrievedChunk]:
        async with tenant_transaction(self._engine, scope) as connection:
            rows = (await connection.execute(query)).all()
        return [
            RetrievedChunk(
                id=row.id,
                document_id=row.document_id,
                document_title=row.title,
                source=row.source,
                content=row.content,
                document_kind=row.kind,
            )
            for row in rows
        ]

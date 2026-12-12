"""Outbound adapter: writes ingested documents and chunks. Connects as the table owner."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, insert, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import document_chunks, documents
from portfolio.domain.ingestion import Chunk, SourceDocument
from portfolio.domain.tenancy import TenantScope


def _tenant_id(owner: TenantScope | None) -> UUID | None:
    return owner.tenant_id if owner else None


class PostgresDocumentWriter:
    def __init__(self, owner_engine: AsyncEngine) -> None:
        self._engine = owner_engine

    async def stored_hash(self, owner: TenantScope | None, source: str) -> str | None:
        tenant_id = _tenant_id(owner)
        query = select(documents.c.content_hash).where(
            documents.c.source == source,
            documents.c.tenant_id.is_(None)
            if tenant_id is None
            else documents.c.tenant_id == tenant_id,
        )
        async with self._engine.connect() as connection:
            stored: str | None = (await connection.execute(query)).scalar_one_or_none()
        return stored

    async def replace(
        self,
        owner: TenantScope | None,
        document: SourceDocument,
        chunks: Sequence[tuple[Chunk, Sequence[float]]],
    ) -> UUID:
        values = {
            "tenant_id": _tenant_id(owner),
            "kind": document.kind.value,
            "title": document.title,
            "source": document.source,
            "content_hash": document.content_hash,
        }
        # One row per (tenant, source): ingesting the same file again updates it.
        upsert = (
            pg_insert(documents)
            .values(**values)
            .on_conflict_do_update(
                index_elements=[documents.c.tenant_id, documents.c.source],
                set_={k: v for k, v in values.items() if k not in ("tenant_id", "source")},
            )
            .returning(documents.c.id)
        )
        async with self._engine.begin() as connection:
            document_id: UUID = (await connection.execute(upsert)).scalar_one()
            await connection.execute(
                delete(document_chunks).where(document_chunks.c.document_id == document_id)
            )
            if chunks:
                # The chunk's tenant is set by a database trigger, from its document.
                await connection.execute(
                    insert(document_chunks),
                    [
                        {
                            "document_id": document_id,
                            "chunk_index": chunk.index,
                            "content": chunk.content,
                            "embedding": list(vector),
                        }
                        for chunk, vector in chunks
                    ],
                )
        return document_id

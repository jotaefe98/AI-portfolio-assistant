"""PostgresDocumentWriter against a real Postgres, as the table owner (the admin CLI)."""

from collections.abc import AsyncIterator
from uuid import UUID, uuid4

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.document_repository import PostgresDocumentRepository
from portfolio.adapters.outbound.db.document_writer import PostgresDocumentWriter
from portfolio.adapters.outbound.db.tables import document_chunks, documents
from portfolio.application.ports import DocumentWriter
from portfolio.domain.documents import DocumentKind
from portfolio.domain.ingestion import Chunk, SourceDocument
from tests.integration.conftest import TwoTenants

pytestmark = [pytest.mark.anyio, pytest.mark.integration]

DIMENSIONS = 768


def _document(source: str, body: str = "Some text.") -> SourceDocument:
    return SourceDocument(kind=DocumentKind.CAREER, title="Career", source=source, body=body)


def _chunks(count: int) -> list[tuple[Chunk, list[float]]]:
    return [
        (Chunk(index=i, content=f"chunk {i}"), [0.01 * (i + 1)] * DIMENSIONS) for i in range(count)
    ]


@pytest.fixture
async def writer(owner_engine: AsyncEngine) -> AsyncIterator[DocumentWriter]:
    yield PostgresDocumentWriter(owner_engine)
    async with owner_engine.begin() as connection:
        await connection.execute(delete(documents).where(documents.c.source.like("writer-test-%")))


async def _chunk_rows(engine: AsyncEngine, document_id: UUID) -> list[tuple[int, UUID | None]]:
    query = (
        select(document_chunks.c.chunk_index, document_chunks.c.tenant_id)
        .where(document_chunks.c.document_id == document_id)
        .order_by(document_chunks.c.chunk_index)
    )
    async with engine.connect() as connection:
        return [(row.chunk_index, row.tenant_id) for row in (await connection.execute(query)).all()]


async def test_stores_a_shared_document_with_its_chunks(
    writer: DocumentWriter, owner_engine: AsyncEngine
) -> None:
    source = f"writer-test-{uuid4()}.md"
    assert await writer.stored_hash(None, source) is None

    document = _document(source)
    document_id = await writer.replace(None, document, _chunks(3))

    assert await writer.stored_hash(None, source) == document.content_hash
    assert await _chunk_rows(owner_engine, document_id) == [(0, None), (1, None), (2, None)]


async def test_replacing_updates_the_document_and_all_its_chunks(
    writer: DocumentWriter, owner_engine: AsyncEngine
) -> None:
    source = f"writer-test-{uuid4()}.md"
    first_id = await writer.replace(None, _document(source), _chunks(3))
    edited = _document(source, body="Edited text.")
    second_id = await writer.replace(None, edited, _chunks(1))

    assert second_id == first_id, "same tenant and source: the same document"
    assert await writer.stored_hash(None, source) == edited.content_hash
    assert len(await _chunk_rows(owner_engine, first_id)) == 1


async def test_a_tenant_document_and_its_chunks_belong_to_that_tenant_only(
    writer: DocumentWriter,
    owner_engine: AsyncEngine,
    app_engine: AsyncEngine,
    two_tenants: TwoTenants,
) -> None:
    a, b = two_tenants.a, two_tenants.b
    source = f"writer-test-{uuid4()}.md"
    document_id = await writer.replace(a.scope, _document(source), _chunks(2))

    tenant_ids = {tenant for _, tenant in await _chunk_rows(owner_engine, document_id)}
    assert tenant_ids == {a.scope.tenant_id}
    # The same source name for another tenant, or for shared, is a different document.
    assert await writer.stored_hash(b.scope, source) is None
    assert await writer.stored_hash(None, source) is None
    # And the API side agrees: A sees it, B does not.
    reader = PostgresDocumentRepository(app_engine)
    assert await reader.get(a.scope, document_id) is not None
    assert await reader.get(b.scope, document_id) is None

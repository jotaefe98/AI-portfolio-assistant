from decimal import Decimal
from types import MappingProxyType
from uuid import uuid4

import pytest

from portfolio.application.ingest import IngestDocument, IngestOutcome
from portfolio.application.model_gateway import ModelGateway
from portfolio.domain.documents import DocumentKind
from portfolio.domain.ingestion import SourceDocument
from portfolio.domain.model_usage import EmbeddingPurpose, ModelPrice, PriceTable
from portfolio.domain.tenancy import TenantScope
from tests.fakes import (
    FakeChatProvider,
    FakeDocumentWriter,
    FakeEmbeddingProvider,
    FakeUsageLog,
)

pytestmark = pytest.mark.anyio

PRICES = PriceTable(
    version="test-1",
    prices=MappingProxyType(
        {"fake-chat": ModelPrice(Decimal(1)), "fake-embedding": ModelPrice(Decimal(1))}
    ),
)
TENANT = TenantScope(tenant_id=uuid4())


class Harness:
    def __init__(self) -> None:
        self.embeddings = FakeEmbeddingProvider()
        self.usage_log = FakeUsageLog()
        self.writer = FakeDocumentWriter()
        gateway = ModelGateway(FakeChatProvider(), self.embeddings, PRICES, self.usage_log)
        self.ingest = IngestDocument(gateway, self.writer)


def _document(
    body: str = "# Career\n\n## Now\n\nBackend work.\n\n## Before\n\nData work.",
) -> SourceDocument:
    return SourceDocument(kind=DocumentKind.CAREER, title="Career", source="career.md", body=body)


async def test_a_new_document_is_chunked_embedded_and_stored() -> None:
    harness = Harness()
    result = await harness.ingest.execute(_document(), owner=None)

    assert (result.outcome, result.chunks) == (IngestOutcome.CREATED, 2)
    stored, chunks = harness.writer.documents[(None, "career.md")]
    assert stored.title == "Career"
    assert len(chunks) == 2
    assert harness.embeddings.purposes == [EmbeddingPurpose.DOCUMENT]


async def test_embedding_costs_are_logged_for_the_owner() -> None:
    harness = Harness()
    await harness.ingest.execute(_document(), owner=TENANT)
    assert [row.context.tenant_id for row in harness.usage_log.rows] == [TENANT.tenant_id]


async def test_shared_documents_are_logged_for_no_tenant() -> None:
    harness = Harness()
    await harness.ingest.execute(_document(), owner=None)
    assert harness.usage_log.rows[0].context.tenant_id is None


async def test_an_unchanged_document_is_skipped_and_costs_nothing() -> None:
    harness = Harness()
    await harness.ingest.execute(_document(), owner=None)
    calls_before = len(harness.usage_log.rows)

    result = await harness.ingest.execute(_document(), owner=None)
    assert (result.outcome, result.chunks) == (IngestOutcome.UNCHANGED, 0)
    assert len(harness.usage_log.rows) == calls_before


async def test_a_changed_document_is_updated() -> None:
    harness = Harness()
    await harness.ingest.execute(_document(), owner=None)
    result = await harness.ingest.execute(_document("Only one section now."), owner=None)
    assert (result.outcome, result.chunks) == (IngestOutcome.UPDATED, 1)


async def test_large_documents_are_embedded_in_batches() -> None:
    harness = Harness()
    body = "\n\n".join(f"## Section {i}\n\nText {i}." for i in range(120))
    result = await harness.ingest.execute(_document(body), owner=None)
    assert result.chunks == 120
    assert len(harness.usage_log.rows) == 3  # 50 + 50 + 20


async def test_the_same_source_for_two_owners_is_two_documents() -> None:
    harness = Harness()
    await harness.ingest.execute(_document(), owner=None)
    result = await harness.ingest.execute(_document(), owner=TENANT)
    assert result.outcome is IngestOutcome.CREATED
    assert len(harness.writer.documents) == 2

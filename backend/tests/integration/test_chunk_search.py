"""PostgresChunkSearch against a real Postgres, as the API's role.

Embeddings here are hand-made unit vectors, so which chunk is "closest" is known exactly.
"""

from collections.abc import AsyncIterator
from dataclasses import dataclass

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.chunk_search import PostgresChunkSearch
from portfolio.adapters.outbound.db.document_writer import PostgresDocumentWriter
from portfolio.adapters.outbound.db.tables import EMBEDDING_DIMENSIONS, documents
from portfolio.application.ports import ChunkSearch
from portfolio.domain.documents import DocumentKind
from portfolio.domain.ingestion import Chunk, SourceDocument
from portfolio.domain.retrieval import RetrievedChunk
from portfolio.domain.tenancy import TenantScope
from tests.integration.conftest import TwoTenants

pytestmark = [pytest.mark.anyio, pytest.mark.integration]

SOURCE_PREFIX = "search-test-"


def _axis(i: int) -> list[float]:
    """A unit vector along axis i: closest to itself, equally far from every other axis."""
    vector = [0.0] * EMBEDDING_DIMENSIONS
    vector[i] = 1.0
    return vector


@dataclass(frozen=True, slots=True)
class Corpus:
    shared_text: str = "Built data pipelines with Airflow."
    a_text: str = "Tenant A job ad: pipelines and Kubernetes."
    b_text: str = "Tenant B job ad: pipelines and Terraform."


async def _store(
    writer: PostgresDocumentWriter, owner: TenantScope | None, name: str, text: str, axis: int
) -> None:
    document = SourceDocument(
        kind=DocumentKind.CAREER if owner is None else DocumentKind.JOB_AD,
        title=name,
        source=f"{SOURCE_PREFIX}{name}.md",
        body=text,
    )
    await writer.replace(owner, document, [(Chunk(0, text), _axis(axis))])


@pytest.fixture
async def corpus(owner_engine: AsyncEngine, two_tenants: TwoTenants) -> AsyncIterator[Corpus]:
    corpus = Corpus()
    writer = PostgresDocumentWriter(owner_engine)
    await _store(writer, None, "shared", corpus.shared_text, axis=0)
    await _store(writer, two_tenants.a.scope, "a", corpus.a_text, axis=1)
    await _store(writer, two_tenants.b.scope, "b", corpus.b_text, axis=2)
    yield corpus
    async with owner_engine.begin() as connection:
        await connection.execute(
            delete(documents).where(documents.c.source.like(f"{SOURCE_PREFIX}%"))
        )


@pytest.fixture
def search(app_engine: AsyncEngine) -> ChunkSearch:
    return PostgresChunkSearch(app_engine)


def _texts(chunks: list[RetrievedChunk]) -> list[str]:
    return [chunk.content for chunk in chunks]


async def test_meaning_search_ranks_the_closest_chunk_first(
    search: ChunkSearch, two_tenants: TwoTenants, corpus: Corpus
) -> None:
    results = await search.by_meaning(two_tenants.a.scope, _axis(1), limit=10)
    texts = _texts(results)
    assert texts[0] == corpus.a_text
    assert corpus.shared_text in texts
    # Each chunk comes with its document's kind (A's own document is a job ad).
    assert results[0].document_kind == "job_ad"


async def test_meaning_search_never_returns_another_tenants_chunks(
    search: ChunkSearch, two_tenants: TwoTenants, corpus: Corpus
) -> None:
    # Even when B's chunk is the exact match for the query.
    results = await search.by_meaning(two_tenants.a.scope, _axis(2), limit=10)
    assert corpus.b_text not in _texts(results)


async def test_keyword_search_matches_any_word_with_stemming(
    search: ChunkSearch, two_tenants: TwoTenants, corpus: Corpus
) -> None:
    # "pipeline" (singular) matches "pipelines"; the question's other words match nothing.
    results = await search.by_keywords(
        two_tenants.a.scope, "What did you build with a pipeline?", limit=10
    )
    assert set(_texts(results)) == {corpus.shared_text, corpus.a_text}


async def test_keyword_search_ranks_chunks_matching_more_words_first(
    search: ChunkSearch, two_tenants: TwoTenants, corpus: Corpus
) -> None:
    results = await search.by_keywords(two_tenants.a.scope, "kubernetes pipelines", limit=10)
    assert _texts(results)[0] == corpus.a_text


async def test_keyword_search_never_returns_another_tenants_chunks(
    search: ChunkSearch, two_tenants: TwoTenants, corpus: Corpus
) -> None:
    assert await search.by_keywords(two_tenants.a.scope, "Terraform", limit=10) == []


async def test_a_question_of_only_stop_words_finds_nothing(
    search: ChunkSearch, two_tenants: TwoTenants, corpus: Corpus
) -> None:
    assert await search.by_keywords(two_tenants.a.scope, "what is the", limit=10) == []

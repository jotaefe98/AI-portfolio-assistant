"""PostgresDocumentRepository against a real Postgres, connected as the API's role."""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from uuid import UUID, uuid4

import pytest
from sqlalchemy import delete, insert
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.document_repository import PostgresDocumentRepository
from portfolio.adapters.outbound.db.tables import documents
from portfolio.application.ports import DocumentRepository
from portfolio.domain.tenancy import TenantScope
from tests.integration.conftest import TwoTenants

pytestmark = [pytest.mark.anyio, pytest.mark.integration]


@dataclass(frozen=True, slots=True)
class ExampleDocuments:
    shared: UUID
    of_a: UUID
    of_b: UUID

    @property
    def all(self) -> set[UUID]:
        return {self.shared, self.of_a, self.of_b}


@pytest.fixture
async def example_documents(
    owner_engine: AsyncEngine, two_tenants: TwoTenants
) -> AsyncIterator[ExampleDocuments]:
    ids = ExampleDocuments(shared=uuid4(), of_a=uuid4(), of_b=uuid4())
    rows = [
        (ids.shared, None, "career"),
        (ids.of_a, two_tenants.a.scope.tenant_id, "job_ad"),
        (ids.of_b, two_tenants.b.scope.tenant_id, "job_ad"),
    ]
    async with owner_engine.begin() as connection:
        for document_id, tenant_id, kind in rows:
            await connection.execute(
                insert(documents).values(
                    id=document_id,
                    tenant_id=tenant_id,
                    kind=kind,
                    title=f"Example {kind}",
                    source=f"{document_id}.md",
                    content_hash="example",
                )
            )
    yield ids
    # Tenant documents go with their tenant; the shared one is removed here.
    async with owner_engine.begin() as connection:
        await connection.execute(delete(documents).where(documents.c.id == ids.shared))


@pytest.fixture
def repository(app_engine: AsyncEngine) -> DocumentRepository:
    # Typed as the port: mypy checks that the adapter really implements it.
    return PostgresDocumentRepository(app_engine)


async def _visible_ids(
    repository: DocumentRepository, scope: TenantScope, ours: set[UUID]
) -> set[UUID]:
    """Only the documents this test created, in case the database holds others."""
    return {document.id for document in await repository.list_visible(scope)} & ours


async def test_each_tenant_sees_shared_plus_its_own(
    repository: DocumentRepository, two_tenants: TwoTenants, example_documents: ExampleDocuments
) -> None:
    ids = example_documents
    assert await _visible_ids(repository, two_tenants.a.scope, ids.all) == {ids.shared, ids.of_a}
    assert await _visible_ids(repository, two_tenants.b.scope, ids.all) == {ids.shared, ids.of_b}


async def test_an_unknown_tenant_sees_only_shared(
    repository: DocumentRepository, example_documents: ExampleDocuments
) -> None:
    stranger = TenantScope(tenant_id=uuid4())
    ids = example_documents
    assert await _visible_ids(repository, stranger, ids.all) == {ids.shared}


async def test_another_tenants_document_looks_like_a_missing_one(
    repository: DocumentRepository, two_tenants: TwoTenants, example_documents: ExampleDocuments
) -> None:
    scope_a = two_tenants.a.scope
    assert await repository.get(scope_a, example_documents.of_b) is None
    assert await repository.get(scope_a, uuid4()) is None


async def test_get_returns_shared_and_own_documents(
    repository: DocumentRepository, two_tenants: TwoTenants, example_documents: ExampleDocuments
) -> None:
    scope_a = two_tenants.a.scope
    shared = await repository.get(scope_a, example_documents.shared)
    own = await repository.get(scope_a, example_documents.of_a)
    assert shared is not None and shared.is_shared
    assert own is not None and own.tenant_id == scope_a.tenant_id

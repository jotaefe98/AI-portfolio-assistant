"""Outbound adapter: documents in Postgres, read for one tenant at a time."""

from uuid import UUID

from sqlalchemy import Row, Select, or_, select
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import documents
from portfolio.adapters.outbound.db.tenant_transaction import tenant_transaction
from portfolio.domain.documents import Document, DocumentKind
from portfolio.domain.tenancy import TenantScope


def _visible_to(scope: TenantScope) -> Select[tuple[UUID, UUID | None, str, str, str]]:
    """The read rule in the query itself: shared, plus the tenant's own.

    Row-Level Security enforces the same rule inside the database. Both are kept on
    purpose: if one of them is ever wrong, the other still holds.
    """
    return select(
        documents.c.id,
        documents.c.tenant_id,
        documents.c.kind,
        documents.c.title,
        documents.c.source,
    ).where(or_(documents.c.tenant_id.is_(None), documents.c.tenant_id == scope.tenant_id))


def _to_document(row: Row[tuple[UUID, UUID | None, str, str, str]]) -> Document:
    return Document(
        id=row.id,
        tenant_id=row.tenant_id,
        kind=DocumentKind(row.kind),
        title=row.title,
        source=row.source,
    )


class PostgresDocumentRepository:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def list_visible(self, scope: TenantScope) -> list[Document]:
        query = _visible_to(scope).order_by(documents.c.title, documents.c.id)
        async with tenant_transaction(self._engine, scope) as connection:
            rows = (await connection.execute(query)).all()
        return [_to_document(row) for row in rows]

    async def get(self, scope: TenantScope, document_id: UUID) -> Document | None:
        query = _visible_to(scope).where(documents.c.id == document_id)
        async with tenant_transaction(self._engine, scope) as connection:
            row = (await connection.execute(query)).one_or_none()
        return _to_document(row) if row else None

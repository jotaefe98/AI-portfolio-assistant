"""Outbound adapter: the asking company and person, read as the API's role (RLS applies)."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import allowed_users, tenants
from portfolio.adapters.outbound.db.tenant_transaction import tenant_transaction
from portfolio.domain.prompting import Audience
from portfolio.domain.tenancy import TenantScope


class PostgresAudienceDirectory:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def get(self, scope: TenantScope, user_id: UUID) -> Audience | None:
        query = (
            select(
                tenants.c.name,
                tenants.c.context_note.label("company_note"),
                allowed_users.c.display_name,
                allowed_users.c.context_note.label("person_note"),
            )
            .join(tenants, tenants.c.id == allowed_users.c.tenant_id)
            .where(allowed_users.c.tenant_id == scope.tenant_id)
            .where(allowed_users.c.id == user_id)
        )
        async with tenant_transaction(self._engine, scope) as connection:
            row = (await connection.execute(query)).one_or_none()
        if row is None:
            return None
        return Audience(
            company=row.name,
            company_note=row.company_note,
            person=row.display_name,
            person_note=row.person_note,
        )

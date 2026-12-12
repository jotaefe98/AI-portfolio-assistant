"""Outbound adapter: tenants, for the admin CLI. Connects as the table owner."""

from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import tenants
from portfolio.domain.tenancy import TenantScope


class PostgresTenantDirectory:
    def __init__(self, owner_engine: AsyncEngine) -> None:
        self._engine = owner_engine

    async def create(self, name: str, context_note: str) -> TenantScope:
        statement = (
            insert(tenants).values(name=name, context_note=context_note).returning(tenants.c.id)
        )
        async with self._engine.begin() as connection:
            return TenantScope(tenant_id=(await connection.execute(statement)).scalar_one())

    async def find_by_name(self, name: str) -> TenantScope | None:
        query = select(tenants.c.id).where(tenants.c.name == name)
        async with self._engine.connect() as connection:
            tenant_id = (await connection.execute(query)).scalar_one_or_none()
        return TenantScope(tenant_id=tenant_id) if tenant_id else None

    async def list_names(self) -> list[str]:
        async with self._engine.connect() as connection:
            rows = await connection.execute(select(tenants.c.name).order_by(tenants.c.name))
            return list(rows.scalars())

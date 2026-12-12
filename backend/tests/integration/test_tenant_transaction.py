"""tenant_transaction against a real Postgres, connected as the API's role."""

from uuid import UUID

import pytest
from sqlalchemy import func, insert, select, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from portfolio.adapters.outbound.db import tables
from portfolio.adapters.outbound.db.tenant_transaction import tenant_transaction
from tests.integration.conftest import TwoTenants

pytestmark = [pytest.mark.anyio, pytest.mark.integration]


async def _current_tenant(connection: AsyncConnection) -> UUID | None:
    result = await connection.execute(text("SELECT app_current_tenant()"))
    tenant_id: UUID | None = result.scalar_one()
    return tenant_id


async def test_sets_the_tenant_for_the_transaction(
    app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    async with tenant_transaction(app_engine, two_tenants.a.scope) as connection:
        assert await _current_tenant(connection) == two_tenants.a.scope.tenant_id


async def test_the_tenant_does_not_leak_into_the_next_transaction(
    app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    async with tenant_transaction(app_engine, two_tenants.a.scope):
        pass
    # Same pooled connection, new transaction that sets no tenant.
    async with app_engine.begin() as connection:
        assert await _current_tenant(connection) is None


async def test_row_level_security_sees_only_the_scoped_tenant(
    app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    async with tenant_transaction(app_engine, two_tenants.a.scope) as connection:
        visible = (await connection.execute(select(tables.tenants.c.id))).scalars().all()
    assert visible == [two_tenants.a.scope.tenant_id]


async def test_rolls_back_on_error(app_engine: AsyncEngine, two_tenants: TwoTenants) -> None:
    tenant = two_tenants.a

    class Boom(Exception):
        pass

    with pytest.raises(Boom):
        async with tenant_transaction(app_engine, tenant.scope) as connection:
            await connection.execute(
                insert(tables.chat_sessions).values(
                    tenant_id=tenant.scope.tenant_id, user_id=tenant.user_id
                )
            )
            raise Boom
    async with tenant_transaction(app_engine, tenant.scope) as connection:
        count = await connection.scalar(select(func.count()).select_from(tables.chat_sessions))
    assert count == 0

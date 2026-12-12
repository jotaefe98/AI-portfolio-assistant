"""A database transaction that acts for exactly one tenant."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from portfolio.domain.tenancy import TenantScope


@asynccontextmanager
async def tenant_transaction(
    engine: AsyncEngine, scope: TenantScope
) -> AsyncIterator[AsyncConnection]:
    """Opens a transaction and tells Postgres which tenant it acts for.

    Row-Level Security reads the tenant from `app.tenant_id` (see `app_current_tenant()`
    in the migrations). The third argument of set_config, `true`, makes the setting end
    with the transaction, so a pooled connection never carries one request's tenant into
    the next. Commits on success, rolls back on any error.
    """
    async with engine.begin() as connection:
        await connection.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(scope.tenant_id)},
        )
        yield connection

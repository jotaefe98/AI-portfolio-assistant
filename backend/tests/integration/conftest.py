"""Shared fixtures for tests against a real, migrated Postgres.

Two connections, like production: the owner (sets up example data, not subject to RLS)
and the app role (what the API uses, RLS always applies). Each test gets fresh example
tenants, each with one user, and they are deleted afterwards.
"""

import os
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from uuid import UUID, uuid4

import pytest
from alembic import command
from sqlalchemy import delete, insert, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from portfolio.adapters.outbound.db import tables
from portfolio.domain.tenancy import Asker, TenantScope
from portfolio.migrate import alembic_config

OWNER_URL = os.environ.get("TEST_MIGRATION_DATABASE_URL")
APP_URL = os.environ.get("TEST_DATABASE_URL")


@dataclass(frozen=True, slots=True)
class ExampleTenant:
    scope: TenantScope
    user_id: UUID


@dataclass(frozen=True, slots=True)
class TwoTenants:
    a: ExampleTenant
    b: ExampleTenant

    @property
    def a_asker(self) -> Asker:
        return Asker(scope=self.a.scope, user_id=self.a.user_id)


@pytest.fixture(scope="session", autouse=True)
def migrated_test_database() -> Iterator[None]:
    """Brings the test database to the latest migration before any integration test.

    Some tests wipe the database (the migration round trip), so they only run against a
    database whose name ends in _test: never the one holding local development data.
    """
    for name, url in (("TEST_MIGRATION_DATABASE_URL", OWNER_URL), ("TEST_DATABASE_URL", APP_URL)):
        database = make_url(url).database if url else None
        if url and not (database or "").endswith("_test"):
            pytest.exit(f"{name} must point to a database whose name ends in _test", returncode=2)
    if OWNER_URL:
        command.upgrade(alembic_config(OWNER_URL), "head")
    yield


@pytest.fixture
async def owner_engine() -> AsyncIterator[AsyncEngine]:
    if not OWNER_URL:
        pytest.skip("TEST_MIGRATION_DATABASE_URL is not set")
    engine = create_async_engine(OWNER_URL)
    yield engine
    await engine.dispose()


@pytest.fixture
async def app_engine() -> AsyncIterator[AsyncEngine]:
    if not APP_URL:
        pytest.skip("TEST_DATABASE_URL is not set")
    # A single pooled connection, so consecutive transactions reuse it: that is how a
    # tenant setting could leak between requests, and the tests prove it does not.
    engine = create_async_engine(APP_URL, pool_size=1, max_overflow=0)
    yield engine
    await engine.dispose()


@pytest.fixture
async def two_tenants(owner_engine: AsyncEngine) -> AsyncIterator[TwoTenants]:
    a = ExampleTenant(scope=TenantScope(tenant_id=uuid4()), user_id=uuid4())
    b = ExampleTenant(scope=TenantScope(tenant_id=uuid4()), user_id=uuid4())
    async with owner_engine.begin() as connection:
        for label, tenant in (("A", a), ("B", b)):
            await connection.execute(
                insert(tables.tenants).values(
                    id=tenant.scope.tenant_id, name=f"Example {label} {tenant.scope.tenant_id}"
                )
            )
            await connection.execute(
                insert(tables.allowed_users).values(
                    id=tenant.user_id,
                    tenant_id=tenant.scope.tenant_id,
                    email=f"{tenant.user_id}@example.test",
                    display_name=f"User {label}",
                )
            )
    yield TwoTenants(a=a, b=b)
    async with owner_engine.begin() as connection:
        ids = [a.scope.tenant_id, b.scope.tenant_id]
        await connection.execute(delete(tables.tenants).where(tables.tenants.c.id.in_(ids)))

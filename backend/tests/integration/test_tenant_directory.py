"""PostgresTenantDirectory against a real Postgres, as the table owner (the admin CLI)."""

from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import tenants
from portfolio.adapters.outbound.db.tenant_directory import PostgresTenantDirectory
from portfolio.application.ports import TenantDirectory

pytestmark = [pytest.mark.anyio, pytest.mark.integration]


@pytest.fixture
async def directory(owner_engine: AsyncEngine) -> AsyncIterator[TenantDirectory]:
    yield PostgresTenantDirectory(owner_engine)
    async with owner_engine.begin() as connection:
        await connection.execute(delete(tenants).where(tenants.c.name.like("directory-test-%")))


async def test_creates_and_finds_a_tenant_by_name(directory: TenantDirectory) -> None:
    name = f"directory-test-{uuid4()}"
    created = await directory.create(name, "A fictional note.")
    assert await directory.find_by_name(name) == created
    assert name in await directory.list_names()


async def test_an_unknown_name_finds_nothing(directory: TenantDirectory) -> None:
    assert await directory.find_by_name(f"directory-test-{uuid4()}") is None

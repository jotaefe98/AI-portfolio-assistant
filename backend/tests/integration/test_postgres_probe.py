"""PostgresProbe against a real Postgres. Needs TEST_DATABASE_URL (the compose DB works)."""

import os
from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from portfolio.adapters.outbound.db.postgres_probe import PostgresProbe

pytestmark = [pytest.mark.anyio, pytest.mark.integration]

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL is not set")
    engine = create_async_engine(TEST_DATABASE_URL)
    yield engine
    await engine.dispose()


async def test_healthy_when_postgres_answers(engine: AsyncEngine) -> None:
    assert await PostgresProbe(engine).is_healthy() is True


async def test_unhealthy_when_postgres_is_unreachable() -> None:
    # Port 1 on localhost: nothing listens there, so the connection is refused at once.
    engine = create_async_engine("postgresql+asyncpg://user:pw@127.0.0.1:1/none")
    try:
        assert await PostgresProbe(engine, timeout_seconds=1).is_healthy() is False
    finally:
        await engine.dispose()

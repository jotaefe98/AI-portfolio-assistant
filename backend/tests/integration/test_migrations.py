"""Migrations against a real Postgres, connected as the table owner.

Needs TEST_MIGRATION_DATABASE_URL (the owner role) and TEST_DATABASE_URL (the API's role).
Wipes the test database and leaves it at the latest version, so other tests can use it.
"""

import asyncio
import os

import asyncpg  # type: ignore[import-untyped]
import pytest
from alembic import command
from alembic.config import Config

from portfolio.migrate import alembic_config

pytestmark = pytest.mark.integration

OWNER_URL = os.environ.get("TEST_MIGRATION_DATABASE_URL")


def _plain(url: str) -> str:
    """asyncpg itself does not understand the SQLAlchemy driver prefix."""
    return url.replace("postgresql+asyncpg://", "postgresql://", 1)


def _fetch(sql: str) -> list[asyncpg.Record]:
    async def run() -> list[asyncpg.Record]:
        assert OWNER_URL
        connection = await asyncpg.connect(_plain(OWNER_URL))
        try:
            return await connection.fetch(sql)  # type: ignore[no-any-return]
        finally:
            await connection.close()

    return asyncio.run(run())


def _app_tables() -> set[str]:
    rows = _fetch(
        "SELECT tablename FROM pg_tables "
        "WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
    )
    return {row["tablename"] for row in rows}


@pytest.fixture(scope="module")
def config() -> Config:
    if not OWNER_URL:
        pytest.skip("TEST_MIGRATION_DATABASE_URL is not set")
    return alembic_config(OWNER_URL)


def test_migrations_go_down_and_up_cleanly(config: Config) -> None:
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    assert _app_tables() == set(), "downgrade left tables behind"
    command.upgrade(config, "head")
    assert _app_tables() >= {"tenants", "documents", "chat_sessions", "llm_usage_logs"}


def test_every_table_has_row_level_security(config: Config) -> None:
    """A new table without RLS would be readable by every tenant: fail loudly instead."""
    command.upgrade(config, "head")
    rows = _fetch(
        "SELECT tablename FROM pg_tables WHERE schemaname = 'public' "
        "AND tablename <> 'alembic_version' AND NOT rowsecurity"
    )
    assert [row["tablename"] for row in rows] == []

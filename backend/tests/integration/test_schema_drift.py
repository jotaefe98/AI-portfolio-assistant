"""The Python table definitions match the database the migrations build.

Migrations are written by hand and are the source of truth; `tables.py` mirrors them for
queries. Alembic's comparison is used here only as a check, never to generate migrations.
"""

import os
from typing import Any

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from portfolio.adapters.outbound.db.tables import metadata

pytestmark = [pytest.mark.anyio, pytest.mark.integration]

OWNER_URL = os.environ.get("TEST_MIGRATION_DATABASE_URL")


def _differences(connection: Connection) -> list[Any]:
    context = MigrationContext.configure(
        connection,
        opts={"compare_type": True, "compare_server_default": True},
    )
    differences: list[Any] = compare_metadata(context, metadata)
    return differences


async def test_table_definitions_match_the_migrated_database() -> None:
    if not OWNER_URL:
        pytest.skip("TEST_MIGRATION_DATABASE_URL is not set")
    engine = create_async_engine(OWNER_URL)
    try:
        async with engine.connect() as connection:
            differences = await connection.run_sync(_differences)
    finally:
        await engine.dispose()
    assert differences == [], "tables.py and the migrations disagree"

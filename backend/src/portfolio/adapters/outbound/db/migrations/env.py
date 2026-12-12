"""Alembic environment: how migrations connect to the database.

The URL is never read from a file: `portfolio.migrate` passes it in from the environment.
Migrations are written by hand, because Row-Level Security policies and indexes must be
explicit, so there is no model metadata to compare against.
"""

import asyncio

from alembic import context
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

config = context.config


def run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=None)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    engine = create_async_engine(config.attributes["database_url"])
    async with engine.connect() as connection:
        await connection.run_sync(run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    raise SystemExit("Offline mode (SQL scripts) is not supported: run against a database.")

asyncio.run(run_async_migrations())

"""Sessions, chat history and the audience, against a real Postgres as the API's role."""

from uuid import uuid4

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.audience_directory import PostgresAudienceDirectory
from portfolio.adapters.outbound.db.chat_history import PostgresChatHistory
from portfolio.adapters.outbound.db.chat_session_repository import (
    PostgresChatSessionRepository,
)
from portfolio.adapters.outbound.db.tables import allowed_users, tenants
from portfolio.application.ports import AudienceDirectory, ChatHistory, ChatSessionRepository
from portfolio.domain.prompting import Turn
from tests.integration.conftest import TwoTenants

pytestmark = [pytest.mark.anyio, pytest.mark.integration]


async def test_a_session_is_found_only_by_its_tenant(
    app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    sessions: ChatSessionRepository = PostgresChatSessionRepository(app_engine)
    a, b = two_tenants.a, two_tenants.b
    session = await sessions.start(a.scope, a.user_id)
    assert await sessions.get(a.scope, session.id) == session
    assert await sessions.get(b.scope, session.id) is None
    assert await sessions.get(a.scope, uuid4()) is None


async def test_history_returns_the_last_messages_oldest_first(
    app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    a = two_tenants.a
    session = await PostgresChatSessionRepository(app_engine).start(a.scope, a.user_id)
    history: ChatHistory = PostgresChatHistory(app_engine)
    for i in range(5):
        await history.append(a.scope, session.id, Turn("user", f"question {i}"))

    recent = await history.recent(a.scope, session.id, limit=3)
    assert [turn.content for turn in recent] == ["question 2", "question 3", "question 4"]


async def test_another_tenant_can_neither_read_nor_write_a_sessions_history(
    app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    a, b = two_tenants.a, two_tenants.b
    session = await PostgresChatSessionRepository(app_engine).start(a.scope, a.user_id)
    history = PostgresChatHistory(app_engine)
    await history.append(a.scope, session.id, Turn("user", "private question"))

    assert await history.recent(b.scope, session.id, limit=10) == []
    # B cannot attach a message to A's session: the (session, tenant) key does not exist.
    with pytest.raises(Exception, match="foreign key"):
        await history.append(b.scope, session.id, Turn("user", "sneaky"))


async def test_the_audience_includes_both_notes(
    app_engine: AsyncEngine, owner_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    a = two_tenants.a
    async with owner_engine.begin() as connection:
        await connection.execute(
            update(tenants).where(tenants.c.id == a.scope.tenant_id).values(context_note="Co note")
        )
        await connection.execute(
            update(allowed_users)
            .where(allowed_users.c.id == a.user_id)
            .values(context_note="Person note")
        )
    directory: AudienceDirectory = PostgresAudienceDirectory(app_engine)
    audience = await directory.get(a.scope, a.user_id)
    assert audience is not None
    assert (audience.person, audience.company_note, audience.person_note) == (
        "User A",
        "Co note",
        "Person note",
    )


async def test_a_user_of_another_tenant_has_no_audience(
    app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    directory = PostgresAudienceDirectory(app_engine)
    assert await directory.get(two_tenants.a.scope, two_tenants.b.user_id) is None

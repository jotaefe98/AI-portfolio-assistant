"""Sessions, chat history and the audience, against a real Postgres as the API's role."""

from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.audience_directory import PostgresAudienceDirectory
from portfolio.adapters.outbound.db.chat_history import PostgresChatHistory
from portfolio.adapters.outbound.db.chat_session_repository import (
    PostgresChatSessionRepository,
)
from portfolio.adapters.outbound.db.tables import (
    allowed_users,
    chat_messages,
    chat_sessions,
    llm_usage_logs,
    tenants,
)
from portfolio.adapters.outbound.db.tenant_transaction import tenant_transaction
from portfolio.adapters.outbound.db.usage_log import PostgresUsageLog
from portfolio.application.ports import AudienceDirectory, ChatHistory, ChatSessionRepository
from portfolio.domain.answers import Confidence
from portfolio.domain.chat import AnswerRecord, CitedSource
from portfolio.domain.model_usage import CallContext, ModelUsage, Operation
from portfolio.domain.prompting import Audience, Turn
from tests.integration.conftest import TwoTenants

pytestmark = [pytest.mark.anyio, pytest.mark.integration]

DELETE_TEST_MODEL = "chat-delete-test-model"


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


async def test_the_audience_is_the_persons_name_and_note_only(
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
    assert audience == Audience(person="User A", person_note="Person note")


async def test_a_user_of_another_tenant_has_no_audience(
    app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    directory = PostgresAudienceDirectory(app_engine)
    assert await directory.get(two_tenants.a.scope, two_tenants.b.user_id) is None


async def test_an_answer_keeps_its_sources_when_reopened(
    app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    a = two_tenants.a
    session = await PostgresChatSessionRepository(app_engine).start(a.scope, a.user_id)
    history = PostgresChatHistory(app_engine)
    source = CitedSource(
        uuid4(),
        "Career",
        "career.md",
        "p95 latency to 180 ms",
        kind="career",
        section="Results",
        context="He cut p95 latency to 180 ms.",
    )
    record = AnswerRecord(answered=True, confidence=Confidence.HIGH, sources=(source,))
    # Saved together, as a question is: the question stays before its answer.
    await history.append_exchange(a.scope, session.id, "How fast?", record, "180 ms.")

    question, answer = await history.all(a.scope, session.id)
    assert question.created_at < answer.created_at
    assert (question.role, question.answer) == ("user", None)
    assert (answer.content, answer.answer) == ("180 ms.", record)
    assert await history.all(two_tenants.b.scope, session.id) == []


async def test_chats_are_listed_newest_first_titled_by_their_first_question(
    app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    a = two_tenants.a
    sessions = PostgresChatSessionRepository(app_engine)
    history = PostgresChatHistory(app_engine)
    older = await sessions.start(a.scope, a.user_id)
    newer = await sessions.start(a.scope, a.user_id)
    await sessions.start(a.scope, a.user_id)  # no messages yet: not listed
    await history.append(a.scope, newer.id, Turn("user", "Newer question"))
    await history.append(a.scope, older.id, Turn("user", "Older question"))
    await history.append(a.scope, older.id, Turn("user", "Older follow-up"))  # now most recent

    summaries = await sessions.summaries(a.scope, a.user_id)
    assert [(s.id, s.title) for s in summaries] == [
        (older.id, "Older question"),
        (newer.id, "Newer question"),
    ]
    assert await sessions.summaries(two_tenants.b.scope, a.user_id) == []


async def test_a_deleted_chat_is_hidden_but_its_rows_and_usage_stay(
    app_engine: AsyncEngine, owner_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    a, b = two_tenants.a, two_tenants.b
    sessions: ChatSessionRepository = PostgresChatSessionRepository(app_engine)
    history = PostgresChatHistory(app_engine)
    session = await sessions.start(a.scope, a.user_id)
    await history.append(a.scope, session.id, Turn("user", "a question"))
    context = CallContext(tenant_id=a.scope.tenant_id, user_id=a.user_id, session_id=session.id)
    await PostgresUsageLog(app_engine).record(
        ModelUsage(
            context=context,
            operation=Operation.CHAT,
            model=DELETE_TEST_MODEL,
            prompt_tokens=10,
            completion_tokens=5,
            latency_ms=100,
            cost_usd=Decimal("0.0001"),
            price_version="test-1",
            succeeded=True,
        )
    )

    # Another tenant, or another person, cannot delete it.
    assert not await sessions.delete(b.scope, a.user_id, session.id)
    assert not await sessions.delete(b.scope, b.user_id, session.id)
    assert not await sessions.delete(a.scope, uuid4(), session.id)
    assert await sessions.get(a.scope, session.id) is not None

    assert await sessions.delete(a.scope, a.user_id, session.id)
    assert await sessions.get(a.scope, session.id) is None
    assert await sessions.list_for_user(a.scope, a.user_id) == []
    assert await sessions.summaries(a.scope, a.user_id) == []
    assert not await sessions.delete(a.scope, a.user_id, session.id)

    # The rows stay: the session (marked), its messages and its usage, still linked.
    async with owner_engine.begin() as connection:
        deleted_at = (
            await connection.execute(
                select(chat_sessions.c.deleted_at).where(chat_sessions.c.id == session.id)
            )
        ).scalar_one()
        messages = (
            await connection.execute(
                select(func.count()).where(chat_messages.c.session_id == session.id)
            )
        ).scalar_one()
        usage = (
            await connection.execute(
                select(llm_usage_logs.c.session_id).where(
                    llm_usage_logs.c.model == DELETE_TEST_MODEL
                )
            )
        ).all()
        await connection.execute(
            delete(llm_usage_logs).where(llm_usage_logs.c.model == DELETE_TEST_MODEL)
        )
    assert deleted_at is not None
    assert messages == 1
    assert [row.session_id for row in usage] == [session.id]


@pytest.mark.parametrize(
    "change",
    [
        {"deleted_at": None},
        {"user_id": "other"},
        {"tenant_id": "other"},
    ],
)
async def test_a_chat_can_only_be_marked_deleted_once_and_never_moved(
    app_engine: AsyncEngine, two_tenants: TwoTenants, change: dict[str, object]
) -> None:
    a, b = two_tenants.a, two_tenants.b
    sessions = PostgresChatSessionRepository(app_engine)
    session = await sessions.start(a.scope, a.user_id)
    assert await sessions.delete(a.scope, a.user_id, session.id)
    values = {
        key: (b.user_id if key == "user_id" else b.scope.tenant_id) if value == "other" else value
        for key, value in change.items()
    }
    with pytest.raises(DBAPIError, match="only be marked deleted"):
        async with tenant_transaction(app_engine, a.scope) as connection:
            await connection.execute(
                update(chat_sessions).where(chat_sessions.c.id == session.id).values(**values)
            )

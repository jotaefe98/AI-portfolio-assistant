"""Counting questions and spend for limits, as the API's role."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.chat_history import PostgresChatHistory
from portfolio.adapters.outbound.db.chat_session_repository import (
    PostgresChatSessionRepository,
)
from portfolio.adapters.outbound.db.tables import llm_usage_logs
from portfolio.adapters.outbound.db.usage_counter import PostgresUsageCounter
from portfolio.domain.limits import Windows
from portfolio.domain.prompting import Turn
from tests.integration.conftest import TwoTenants

pytestmark = [pytest.mark.anyio, pytest.mark.integration]

HOUR_AGO = datetime.now(UTC) - timedelta(hours=1)
# Every window starting an hour ago, so this test's rows count in all of them.
LAST_HOUR = Windows(minute_ago=HOUR_AGO, start_of_day=HOUR_AGO, start_of_month=HOUR_AGO)
LATER = datetime.now(UTC) + timedelta(hours=1)


async def _spend(engine: AsyncEngine, tenant_id: object, user_id: object, usd: str) -> None:
    async with engine.begin() as connection:
        await connection.execute(
            insert(llm_usage_logs).values(
                tenant_id=tenant_id,
                user_id=user_id,
                operation="chat",
                model="fake-chat",
                prompt_tokens=1,
                completion_tokens=1,
                latency_ms=1,
                cost_usd=Decimal(usd),
                price_version="test",
                status="ok",
            )
        )


async def test_counts_only_the_users_own_questions(
    app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    a = two_tenants.a
    session = await PostgresChatSessionRepository(app_engine).start(a.scope, a.user_id)
    history = PostgresChatHistory(app_engine)
    await history.append(a.scope, session.id, Turn("user", "one"))
    await history.append(a.scope, session.id, Turn("assistant", "answer"))
    await history.append(a.scope, session.id, Turn("user", "two"))

    counter = PostgresUsageCounter(app_engine)
    used = await counter.usage(a.scope, a.user_id, LAST_HOUR)
    assert (used.questions_last_minute, used.questions_today) == (2, 2)
    assert (await counter.usage(a.scope, uuid4(), LAST_HOUR)).questions_today == 0
    assert (await counter.usage(two_tenants.b.scope, a.user_id, LAST_HOUR)).questions_today == 0
    later = Windows(minute_ago=LATER, start_of_day=HOUR_AGO, start_of_month=HOUR_AGO)
    assert (await counter.usage(a.scope, a.user_id, later)).questions_last_minute == 0


async def test_spend_per_user_per_tenant_and_global(
    owner_engine: AsyncEngine, app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    a, b = two_tenants.a, two_tenants.b
    await _spend(owner_engine, a.scope.tenant_id, a.user_id, "0.10")
    await _spend(owner_engine, a.scope.tenant_id, None, "0.05")
    await _spend(owner_engine, b.scope.tenant_id, b.user_id, "0.20")
    await _spend(owner_engine, None, None, "0.01")  # admin CLI, no tenant

    used = await PostgresUsageCounter(app_engine).usage(a.scope, a.user_id, LAST_HOUR)
    assert used.user_spend_today == Decimal("0.10")
    assert used.tenant_spend_today == Decimal("0.15")
    assert used.global_spend_today >= Decimal("0.36")
    assert used.global_spend_this_month >= Decimal("0.36")
    future = Windows(minute_ago=LATER, start_of_day=LATER, start_of_month=LATER)
    nothing = await PostgresUsageCounter(app_engine).usage(a.scope, a.user_id, future)
    assert nothing.user_spend_today == nothing.tenant_spend_today == 0

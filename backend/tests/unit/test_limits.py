from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from portfolio.application.limits import CheckLimits
from portfolio.domain.limits import Limit, LimitReached, UsageSoFar, Windows, first_limit_reached
from portfolio.domain.tenancy import Asker, TenantScope
from tests.fakes import FakeUsageCounter
from tests.unit.test_ask import LIMITS

ROOM = UsageSoFar(
    questions_last_minute=4,
    questions_today=49,
    user_spend_today=Decimal("0.49"),
    tenant_spend_today=Decimal("1.99"),
    global_spend_today=Decimal("4.99"),
    global_spend_this_month=Decimal("29.99"),
)


def test_just_under_every_limit_is_allowed() -> None:
    assert first_limit_reached(LIMITS, ROOM) is None


@pytest.mark.parametrize(
    ("field", "value", "limit"),
    [
        ("questions_last_minute", 5, Limit.QUESTIONS_PER_MINUTE),
        ("questions_today", 50, Limit.QUESTIONS_PER_DAY),
        ("user_spend_today", Decimal("0.50"), Limit.USER_DAILY_SPEND),
        ("tenant_spend_today", Decimal(2), Limit.TENANT_DAILY_SPEND),
        ("global_spend_today", Decimal(5), Limit.GLOBAL_DAILY_SPEND),
        ("global_spend_this_month", Decimal(30), Limit.GLOBAL_MONTHLY_SPEND),
    ],
)
def test_each_limit_trips_when_it_has_no_room(
    field: str, value: int | Decimal, limit: Limit
) -> None:
    used = replace(ROOM, **{field: value})  # type: ignore[arg-type]
    assert first_limit_reached(LIMITS, used) is limit


def test_days_and_months_are_utc_calendar_periods() -> None:
    windows = Windows.at(datetime(2026, 12, 12, 10, 30, tzinfo=UTC))
    assert windows.start_of_day == datetime(2026, 12, 12, tzinfo=UTC)
    assert windows.start_of_month == datetime(2026, 12, 1, tzinfo=UTC)
    assert windows.minute_ago == datetime(2026, 12, 12, 10, 29, tzinfo=UTC)


def test_every_limit_has_a_message_for_the_user() -> None:
    assert all(LimitReached(limit).message for limit in Limit)


@pytest.mark.anyio
async def test_the_check_raises_with_the_reached_limit() -> None:
    check = CheckLimits(FakeUsageCounter(user_spend=Decimal(1)), LIMITS)
    with pytest.raises(LimitReached) as reached:
        await check.execute(Asker(TenantScope(uuid4()), uuid4()))
    assert reached.value.limit is Limit.USER_DAILY_SPEND

"""Rate limits and spend caps (circuit breakers), checked before a question costs anything.

Everything is counted from what is already stored (questions asked, metered model calls),
so the limits hold across restarts and across several copies of the API.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from enum import StrEnum


class Limit(StrEnum):
    QUESTIONS_PER_MINUTE = "questions_per_minute"
    QUESTIONS_PER_DAY = "questions_per_day"
    USER_DAILY_SPEND = "user_daily_spend"
    TENANT_DAILY_SPEND = "tenant_daily_spend"
    GLOBAL_DAILY_SPEND = "global_daily_spend"
    GLOBAL_MONTHLY_SPEND = "global_monthly_spend"


_TODAYS_BUDGET = "The assistant has reached today's budget. It resets at 00:00 UTC."
_MESSAGES = {
    Limit.QUESTIONS_PER_MINUTE: "That is a lot of questions at once. Wait a minute and try again.",
    Limit.QUESTIONS_PER_DAY: "You have reached today's question limit. It resets at 00:00 UTC.",
    Limit.USER_DAILY_SPEND: _TODAYS_BUDGET,
    Limit.TENANT_DAILY_SPEND: _TODAYS_BUDGET,
    Limit.GLOBAL_DAILY_SPEND: _TODAYS_BUDGET,
    Limit.GLOBAL_MONTHLY_SPEND: "The assistant has reached this month's budget.",
}


class LimitReached(Exception):
    def __init__(self, limit: Limit) -> None:
        super().__init__(limit.value)
        self.limit = limit
        self.message = _MESSAGES[limit]


@dataclass(frozen=True, slots=True)
class Limits:
    questions_per_minute: int
    questions_per_day: int
    user_daily_usd: Decimal
    tenant_daily_usd: Decimal
    global_daily_usd: Decimal
    global_monthly_usd: Decimal


@dataclass(frozen=True, slots=True)
class PersonalUsage:
    """One person's own usage against their limits, to show them. Company-wide and global
    budgets are not included: they would reveal other people's activity."""

    questions_last_minute: int
    questions_per_minute: int
    questions_today: int
    questions_per_day: int
    spend_today_usd: Decimal
    daily_spend_limit_usd: Decimal
    resets_at: datetime  # the next UTC midnight, when the daily counts start again


@dataclass(frozen=True, slots=True)
class UsageSoFar:
    """What has been used already. Days and months are UTC calendar days and months."""

    questions_last_minute: int
    questions_today: int
    user_spend_today: Decimal
    tenant_spend_today: Decimal
    global_spend_today: Decimal
    global_spend_this_month: Decimal


@dataclass(frozen=True, slots=True)
class Windows:
    minute_ago: datetime
    start_of_day: datetime
    start_of_month: datetime

    @classmethod
    def at(cls, now: datetime) -> Windows:
        now = now.astimezone(UTC)
        day = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return cls(
            minute_ago=now - timedelta(minutes=1),
            start_of_day=day,
            start_of_month=day.replace(day=1),
        )


def first_limit_reached(limits: Limits, used: UsageSoFar) -> Limit | None:
    """The first limit with no room left for one more question, or None.

    Spend caps are checked against what is already spent, so one question can go over a cap
    by its own cost (a fraction of a cent); the next question is then refused.
    """
    checks = (
        (Limit.QUESTIONS_PER_MINUTE, used.questions_last_minute >= limits.questions_per_minute),
        (Limit.QUESTIONS_PER_DAY, used.questions_today >= limits.questions_per_day),
        (Limit.USER_DAILY_SPEND, used.user_spend_today >= limits.user_daily_usd),
        (Limit.TENANT_DAILY_SPEND, used.tenant_spend_today >= limits.tenant_daily_usd),
        (Limit.GLOBAL_DAILY_SPEND, used.global_spend_today >= limits.global_daily_usd),
        (
            Limit.GLOBAL_MONTHLY_SPEND,
            used.global_spend_this_month >= limits.global_monthly_usd,
        ),
    )
    return next((limit for limit, reached in checks if reached), None)

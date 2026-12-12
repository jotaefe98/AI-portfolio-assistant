"""Use case: refuse a question before any model call when a limit has no room left."""

import logging

from portfolio.application.access import Now, utc_now
from portfolio.application.ports import UsageCounter
from portfolio.domain.limits import LimitReached, Limits, UsageSoFar, Windows, first_limit_reached
from portfolio.domain.tenancy import Asker

log = logging.getLogger(__name__)


class CheckLimits:
    def __init__(self, counter: UsageCounter, limits: Limits, now: Now = utc_now) -> None:
        self._counter = counter
        self._limits = limits
        self._now = now

    async def execute(self, asker: Asker) -> None:
        """Raises LimitReached if the asker may not ask another question right now."""
        windows = Windows.at(self._now())
        scope, user_id, counter = asker.scope, asker.user_id, self._counter
        used = UsageSoFar(
            questions_last_minute=await counter.questions_since(scope, user_id, windows.minute_ago),
            questions_today=await counter.questions_since(scope, user_id, windows.start_of_day),
            user_spend_today=await counter.spend_since(scope, windows.start_of_day, user_id),
            tenant_spend_today=await counter.spend_since(scope, windows.start_of_day),
            global_spend_today=await counter.global_spend_since(windows.start_of_day),
            global_spend_this_month=await counter.global_spend_since(windows.start_of_month),
        )
        limit = first_limit_reached(self._limits, used)
        if limit is not None:
            log.warning(
                "limit_reached",
                extra={"limit": limit.value, "tenant_id": str(scope.tenant_id)},
            )
            raise LimitReached(limit)

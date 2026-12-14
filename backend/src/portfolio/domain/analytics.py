"""Product events: what happened, for whom, never what was said.

Events carry ids and counts only. Question text, answers, names and context notes never
leave the database (look for *Telemetry* and *Audience context*).
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from uuid import UUID

from portfolio.domain.model_usage import ModelUsage

Property = str | int | float | bool | None

LOGGED_IN = "logged in"
CHAT_STARTED = "chat started"
QUESTION_ASKED = "question asked"
MODEL_CALLED = "model called"


@dataclass(frozen=True, slots=True)
class ProductEvent:
    name: str
    # None for work done for nobody in particular (e.g. embedding shared documents).
    user_id: UUID | None
    tenant_id: UUID | None
    properties: Mapping[str, Property] = field(default_factory=lambda: MappingProxyType({}))


def model_called(usage: ModelUsage) -> ProductEvent:
    """The usage log row as an event, so cost per tenant can be charted next to product use.
    The Postgres log stays the source of truth (it is what spend limits read)."""
    return ProductEvent(
        name=MODEL_CALLED,
        user_id=usage.context.user_id,
        tenant_id=usage.context.tenant_id,
        properties=MappingProxyType(
            {
                "operation": usage.operation.value,
                "model": usage.model,
                "prompt_tokens": usage.prompt_tokens,
                "completion_tokens": usage.completion_tokens,
                "latency_ms": usage.latency_ms,
                "cost_usd": float(usage.cost_usd),
                "price_version": usage.price_version,
                "succeeded": usage.succeeded,
                "error": usage.error,
                "chat_id": str(usage.context.session_id) if usage.context.session_id else None,
            }
        ),
    )

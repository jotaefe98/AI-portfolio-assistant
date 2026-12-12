"""Model calls and what they cost: the facts the gateway meters and logs."""

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from types import MappingProxyType
from typing import Any
from uuid import UUID

TOKENS_PER_PRICE_UNIT = 1_000_000
# llm_usage_logs.cost_usd holds 8 decimal places.
COST_PRECISION = Decimal("0.00000001")


class Operation(StrEnum):
    CHAT = "chat"
    EMBEDDING = "embedding"


class EmbeddingPurpose(StrEnum):
    """Some embedding models encode stored text and search queries differently."""

    DOCUMENT = "document"
    QUERY = "query"


class UnknownModelPrice(Exception):
    """No price for this model: the call is refused, because it could not be metered."""


class ModelCallFailed(Exception):
    """The provider failed. The failed call is still logged."""


@dataclass(frozen=True, slots=True)
class CallContext:
    """Who a model call is made for. Every call carries one, so every cost is attributed.

    `tenant_id` is None only for work done for nobody in particular, such as embedding
    shared career documents from the admin CLI.
    """

    tenant_id: UUID | None
    user_id: UUID | None = None
    session_id: UUID | None = None


@dataclass(frozen=True, slots=True)
class ChatMessage:
    role: str  # "system", "user" or "assistant"
    content: str


@dataclass(frozen=True, slots=True)
class ChatRequest:
    messages: tuple[ChatMessage, ...]
    # A JSON schema the answer must follow (structured output). None: free text.
    response_schema: MappingProxyType[str, Any] | None = None
    temperature: float = 0.2


@dataclass(frozen=True, slots=True)
class ChatCompletion:
    """What a provider returns: the text, and the tokens it counted."""

    text: str
    prompt_tokens: int
    completion_tokens: int


@dataclass(frozen=True, slots=True)
class Embeddings:
    vectors: tuple[tuple[float, ...], ...]
    prompt_tokens: int


@dataclass(frozen=True, slots=True)
class ModelPrice:
    """USD per million tokens. Output includes any "thinking" tokens the model bills."""

    input_per_million: Decimal
    output_per_million: Decimal = Decimal(0)

    def cost(self, prompt_tokens: int, completion_tokens: int) -> Decimal:
        total = (
            prompt_tokens * self.input_per_million + completion_tokens * self.output_per_million
        ) / TOKENS_PER_PRICE_UNIT
        return total.quantize(COST_PRECISION, rounding=ROUND_HALF_UP)


@dataclass(frozen=True, slots=True)
class PriceTable:
    """Prices we own and version, so every logged cost can be traced to a price list.

    Costs are computed, never estimated after the fact: tokens times this table.
    """

    version: str
    prices: MappingProxyType[str, ModelPrice] = field(default_factory=lambda: MappingProxyType({}))

    def price_of(self, model: str) -> ModelPrice:
        try:
            return self.prices[model]
        except KeyError:
            raise UnknownModelPrice(model) from None


@dataclass(frozen=True, slots=True)
class ModelUsage:
    """One row of the usage log. Metadata only: prompts and answers are never stored here."""

    context: CallContext
    operation: Operation
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    cost_usd: Decimal
    price_version: str
    succeeded: bool
    error: str | None = None

"""Use case: the only door to any model. Every call is priced, timed and logged."""

import asyncio
import logging
import time
from decimal import Decimal

from portfolio.application.ports import (
    Analytics,
    ChatProvider,
    Clock,
    EmbeddingProvider,
    NoAnalytics,
    UsageLog,
)
from portfolio.domain.analytics import model_called
from portfolio.domain.model_usage import (
    CallContext,
    ChatCompletion,
    ChatRequest,
    EmbeddingPurpose,
    Embeddings,
    ModelCallFailed,
    ModelUsage,
    Operation,
    PriceTable,
)

log = logging.getLogger(__name__)

# Longest a single model call may take. A stuck provider must not hold a question open.
DEFAULT_TIMEOUT_SECONDS = 20.0


class ModelGateway:
    def __init__(
        self,
        chat: ChatProvider,
        embeddings: EmbeddingProvider,
        prices: PriceTable,
        usage_log: UsageLog,
        clock: Clock = time.monotonic,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        analytics: Analytics | None = None,
    ) -> None:
        # Fail at startup, not at the first call, if a configured model has no price.
        prices.price_of(chat.model)
        prices.price_of(embeddings.model)
        self._chat = chat
        self._embeddings = embeddings
        self._prices = prices
        self._usage_log = usage_log
        self._clock = clock
        self._timeout = timeout_seconds
        self._analytics = analytics or NoAnalytics()

    async def chat(self, context: CallContext, request: ChatRequest) -> ChatCompletion:
        model = self._chat.model
        price = self._prices.price_of(model)
        started = self._clock()
        try:
            async with asyncio.timeout(self._timeout):
                completion = await self._chat.complete(request)
        except Exception as error:
            await self._record_failure(context, Operation.CHAT, model, started, error)
            raise ModelCallFailed(model) from error
        await self._record(
            ModelUsage(
                context=context,
                operation=Operation.CHAT,
                model=model,
                prompt_tokens=completion.prompt_tokens,
                completion_tokens=completion.completion_tokens,
                latency_ms=self._elapsed_ms(started),
                cost_usd=price.cost(completion.prompt_tokens, completion.completion_tokens),
                price_version=self._prices.version,
                succeeded=True,
            )
        )
        return completion

    async def embed(
        self, context: CallContext, texts: tuple[str, ...], purpose: EmbeddingPurpose
    ) -> Embeddings:
        model = self._embeddings.model
        price = self._prices.price_of(model)
        started = self._clock()
        try:
            async with asyncio.timeout(self._timeout):
                embeddings = await self._embeddings.embed(texts, purpose)
        except Exception as error:
            await self._record_failure(context, Operation.EMBEDDING, model, started, error)
            raise ModelCallFailed(model) from error
        await self._record(
            ModelUsage(
                context=context,
                operation=Operation.EMBEDDING,
                model=model,
                prompt_tokens=embeddings.prompt_tokens,
                completion_tokens=0,
                latency_ms=self._elapsed_ms(started),
                cost_usd=price.cost(embeddings.prompt_tokens, 0),
                price_version=self._prices.version,
                succeeded=True,
            )
        )
        return embeddings

    def _elapsed_ms(self, started: float) -> int:
        return max(0, round((self._clock() - started) * 1000))

    async def _record_failure(
        self,
        context: CallContext,
        operation: Operation,
        model: str,
        started: float,
        error: Exception,
    ) -> None:
        # Tokens are unknown when the provider fails; failed calls are logged at no cost.
        await self._record(
            ModelUsage(
                context=context,
                operation=operation,
                model=model,
                prompt_tokens=0,
                completion_tokens=0,
                latency_ms=self._elapsed_ms(started),
                cost_usd=Decimal(0),
                price_version=self._prices.version,
                succeeded=False,
                error=type(error).__name__,
            )
        )

    async def _record(self, usage: ModelUsage) -> None:
        """A failing log write must not break the user's request: report it and go on."""
        try:
            await self._usage_log.record(usage)
        except Exception:
            log.exception(
                "usage_log_write_failed",
                extra={"model": usage.model, "cost_usd": str(usage.cost_usd)},
            )
        self._analytics.capture(model_called(usage))

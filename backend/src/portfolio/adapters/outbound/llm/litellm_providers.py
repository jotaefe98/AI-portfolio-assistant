"""Outbound adapter: chat and embedding models through LiteLLM.

LiteLLM speaks to many providers with one interface, so changing model or provider is a
config change (the model name, e.g. "gemini/gemini-3.1-flash-lite"). Provider keys are
read by LiteLLM from the environment (e.g. GEMINI_API_KEY).
"""

import os
from collections.abc import Mapping
from typing import Any

# Use the price map bundled with LiteLLM instead of downloading one at import time. We do
# not use its prices anyway: our own price table is the source of truth.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

import litellm

from portfolio.domain.model_usage import (
    ChatCompletion,
    ChatRequest,
    EmbeddingPurpose,
    Embeddings,
)

litellm.suppress_debug_info = True

DEFAULT_TIMEOUT_SECONDS = 60.0

# How the provider should encode text: stored documents and search queries differ.
_TASK_TYPES = {
    EmbeddingPurpose.DOCUMENT: "RETRIEVAL_DOCUMENT",
    EmbeddingPurpose.QUERY: "RETRIEVAL_QUERY",
}


class LiteLLMChatProvider:
    def __init__(
        self,
        model: str,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        call_options: Mapping[str, Any] | None = None,
    ) -> None:
        self.model = model
        self._timeout = timeout_seconds
        # Extra LiteLLM arguments; tests use `mock_response` to stub the provider.
        self._call_options = dict(call_options or {})

    async def complete(self, request: ChatRequest) -> ChatCompletion:
        options: dict[str, Any] = {}
        if request.response_schema is not None:
            options["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "answer",
                    "strict": True,
                    "schema": dict(request.response_schema),
                },
            }
        response = await litellm.acompletion(
            model=self.model,
            messages=[{"role": m.role, "content": m.content} for m in request.messages],
            temperature=request.temperature,
            timeout=self._timeout,
            **options,
            **self._call_options,
        )
        usage = response.usage
        return ChatCompletion(
            text=response.choices[0].message.content or "",
            prompt_tokens=int(usage.prompt_tokens),
            completion_tokens=int(usage.completion_tokens),
        )


class LiteLLMEmbeddingProvider:
    def __init__(
        self,
        model: str,
        dimensions: int,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        call_options: Mapping[str, Any] | None = None,
    ) -> None:
        self.model = model
        self._dimensions = dimensions
        self._timeout = timeout_seconds
        self._call_options = dict(call_options or {})

    async def embed(self, texts: tuple[str, ...], purpose: EmbeddingPurpose) -> Embeddings:
        response = await litellm.aembedding(
            model=self.model,
            input=list(texts),
            dimensions=self._dimensions,
            task_type=_TASK_TYPES[purpose],
            timeout=self._timeout,
            **self._call_options,
        )
        vectors = tuple(tuple(float(x) for x in item["embedding"]) for item in response.data)
        if any(len(vector) != self._dimensions for vector in vectors):
            raise ValueError(f"expected {self._dimensions}-dimension embeddings")
        prompt_tokens = int(response.usage.prompt_tokens) if response.usage else 0
        return Embeddings(vectors=vectors, prompt_tokens=prompt_tokens)

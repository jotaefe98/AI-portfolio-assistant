# 0005. Gemini via LiteLLM, schema-enforced and citation-grounded answers

- **Status:** Proposed
- **Version:** 1.0
- **Date:** 2026-12-12

## Context
We start on Gemini but do not want to be tied to it. An assistant facing hiring teams must not
invent facts about a career, and the frontend needs predictable output to render.

## Decision
- All model calls go through `LLMPort` / `EmbeddingPort`. The adapter uses **LiteLLM**, so
  changing model or provider is a config change.
- Answers must match a JSON schema (Pydantic model) such as
  `{answer, citations: [{chunk_id, quote}], confidence}`. The schema is enforced with the
  provider's structured-output mode and validated again server-side.
- Embeddings also go through LiteLLM: a Gemini embedding model at **768 dimensions**.
- Every citation must reference a chunk that was actually retrieved; invalid citations fail
  validation. If there is no supporting context, the assistant says so instead of guessing.

## Alternatives considered
- **Calling the Gemini SDK directly.** It is simpler, but provider lock-in leaks into the code.
- **Free-text answers.** These are harder to verify and render, and nothing stops hallucinated claims.

## Consequences
- Provider swap means an env var change plus a pricing table update.
- We need retry/repair logic when the model returns invalid JSON (count it in telemetry).

## Open questions
- Exact embedding model (must support 768-dim output).
- What to do on validation failure: one repair retry, then a graceful error?
- Streaming vs full JSON response (structured output makes streaming harder).

# 0005. Gemini via LiteLLM, schema-enforced and citation-grounded answers

- **Status:** Proposed
- **Version:** 1.7
- **Date:** 2026-12-12

## Context
We start on Gemini but do not want to be tied to it. An assistant facing hiring teams must not
invent facts about a career, and the frontend needs predictable output to render.

## Decision
- All model calls go through `LLMPort` / `EmbeddingPort`. The adapter uses **LiteLLM**, so
  changing model or provider is a config change.
- Answers must match a JSON schema: `{answered, conversational, answer,
  citations: [{source, quote}], confidence}`. The schema is enforced with the provider's structured-output mode and
  validated again server-side.
- **Sources are numbered** [1]..[n] in the prompt and the model cites the number, which the
  server maps back to the chunk. Short numbers cost fewer tokens than chunk IDs and cannot be
  mistyped into another valid ID.
- **Server-side checks:** a citation must name a retrieved source and quote it word for word
  (case, spacing and Markdown bold or code marks ignored). A model sometimes adds or changes
  a word at the edge of an otherwise exact quote ("he owned…" for "and owned…"): up to two
  words may be dropped from each end, and the rest is kept only if it matches exactly and is
  at least three quarters of the quote (and 4 words). Only that exact part is stored and
  shown, so a quote never contains a word the source does not; an answer that claims something (`answered: true`) must cite at
  least one source; `answered: false` means "the sources do not say", with no citations;
  every link in an answer must appear in a retrieved source, so the model can share a
  project's link but never invent one. The chat renders those links as clickable.
- **Small talk without sources:** `conversational: true` marks a greeting, thanks or an
  off-topic request steered back to the candidate. It states no facts, so it needs no
  citation, and it is capped at 600 characters so it cannot carry an uncited answer. It is
  shown as a normal reply, not as "not in the documents". The prompt asks every reply,
  including these, to end with a call to action: a follow-up question worth asking next.
- **Language and tone:** replies are in the language of the question, with the facts
  translated; quotes stay word for word in the source's language. Because the sources are
  in English, a rule in the system message alone was not enough: a one-line reminder is
  also appended to the latest question when it is sent (not stored). Replies open with the
  answer, not the candidate's full name, avoid inflated words ("extensive", "proven") the
  sources do not use, and "tell me more" must add something new or say there is nothing.
- **On a failed check:** one repair attempt (the model sees its output and the reason), then a
  safe fallback that says no reliable answer was found. An unchecked answer is never returned.
  Rejections are logged with their reason.
- **Timeout:** one model call may take at most `MODEL_TIMEOUT_SECONDS` (20 s by default).
  The gateway enforces it itself, not only the provider library, so a stuck provider cannot
  hold a question open. A timed-out call is logged as failed, and the person is told the
  assistant is temporarily unavailable and can try again.
- Embeddings also go through LiteLLM: a Gemini embedding model at **768 dimensions**.
- **Models today:** `gemini/gemini-3.1-flash-lite` for chat and `gemini/gemini-embedding-001`
  for embeddings (documents and queries are encoded with different task types). Exact model
  names are pinned in config (`CHAT_MODEL`, `EMBEDDING_MODEL`), never a "latest" alias that
  could change model, behaviour and price without notice.
- **One door:** providers are adapters behind provider ports, and use cases only ever reach
  them through the metering gateway (look for *Telemetry*). A model with no entry in the
  price table is refused when the app starts, because its calls could not be metered.
- **Free tier for development only:** on the free tier the provider may use prompts and
  answers to improve its products, so it is used with fictional data only. Real company
  material requires a paid key (or another provider) before the first real tenant.
- Every citation must reference a chunk that was actually retrieved; invalid citations fail
  validation. If there is no supporting context, the assistant says so instead of guessing.

## Alternatives considered
- **Calling the Gemini SDK directly.** It is simpler, but provider lock-in leaks into the code.
- **Free-text answers.** These are harder to verify and render, and nothing stops hallucinated claims.

## Consequences
- Provider swap means an env var change plus a pricing table update.
- We need retry/repair logic when the model returns invalid JSON (count it in telemetry).

## Open questions
- Streaming vs full JSON response (structured output makes streaming harder).

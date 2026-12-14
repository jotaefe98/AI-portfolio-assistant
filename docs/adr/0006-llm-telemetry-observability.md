# 0006. Per-call LLM telemetry in Postgres + PostHog observability

- **Status:** Proposed
- **Version:** 1.2
- **Date:** 2026-12-14

## Context
Model calls cost money, and production AI roles expect the cost of every model call
to be visible. We also want product analytics: what people ask and where they drop off.

## Decision
- Every LLM and embedding call logs a row to `llm_usage_logs`: model, prompt/completion tokens,
  latency ms, USD cost, status/error, `session_id`, `tenant_id` and timestamp.
- Cost is **deterministic**: tokens × a versioned price table we own, not a number estimated after the fact.
- Logging happens in the metering gateway that wraps every provider, so no call can skip it.
- Each row records the **price table version** its cost was computed with. Costs use paid
  list prices even during free-tier development, so logs and spend limits show the real bill.
- **Failed calls are logged too**, at zero cost (tokens are unknown), with the error type.
- **Metadata only:** prompts and answers are never stored in the usage log.
- PostHog receives product events and LLM events for dashboards. It sits behind the
  `Analytics` port, and is off when no key is configured.
  - Events: logged in, chat started, question asked (answered or not, citations, follow-up)
    and model called (the usage log row: model, tokens, latency, cost, status).
  - **Sent from the backend only.** The browser loads no tracking script, so there is no
    cookie banner and nothing an ad blocker can drop; the backend already knows who asked.
  - **Ids and counts only:** no question or answer text, no names, emails or notes.
  - Events are grouped by tenant, which gives the cost and usage view per company.
  - The EU instance keeps the data in the EU. Sending is batched in the background and a
    failure is logged and ignored, so analytics never slows or breaks a request.
- The Postgres log is the source of truth (it is also what spend limits read, look for *Security*); PostHog is for exploration.

## Alternatives considered
- **Relying on the provider's billing console.** It is delayed, has no per-session view and cannot drive spend limits.
- **LiteLLM proxy server with its own DB.** It is another service to run; the LiteLLM SDK plus our own table is enough.

## Consequences
- The price table must be updated when providers change prices.
- Telemetry writes must not break the user request (catch and log failures).

## Open questions
- None for now. (Storing prompt text in the usage log was decided against: metadata only.)

# 0009. Testing strategy by hexagonal layer

- **Status:** Proposed
- **Version:** 1.4
- **Date:** 2026-12-12

## Context
Hexagonal architecture makes most logic testable without infrastructure. Code is
largely written with agentic tools, so tests are how changes get verified.

## Decision
Target mix: **~70% unit, ~25% integration, ~5% manual end-to-end smoke test.**
- **Unit:** domain + application use cases with in-memory fake adapters. No network, no DB.
- **Integration:** each adapter against the real thing it wraps: a real Postgres with pgvector
  in a container, the HTTP API through the framework's test client, and the LLM adapter with a
  stubbed HTTP layer.
  Database tests connect like production: example data is created as the table owner, and
  the code under test runs as the API's role, so Row-Level Security applies to it.
  They use a separate database whose name must end in `_test`, because some of them wipe it.
  The model adapters are tested with the model library's built-in mock, with no network.
- **Live:** a few opt-in tests call the real model provider through the whole gateway.
  They cost tokens, so they run only when asked (`RUN_LIVE_MODEL_TESTS=1`), never in CI.
- **Frontend:** the same idea by layer, with fakes for the API (look for *Frontend architecture*).
- **E2E smoke:** a manual checklist after each deploy (log in, ask a question, check citations, check the usage row).

## Alternatives considered
- **Mostly E2E tests.** They are slow and flaky, and they need real LLM calls (cost, non-determinism).

## Consequences
- Fakes must be kept in sync with port contracts. Consider shared contract tests that
  run against both the fake and the real adapter.
- Retrieval quality needs its own eval set (look for *Retrieval*); unit tests do not cover it.

# 0001. Hexagonal architecture (ports & adapters)

- **Status:** Proposed
- **Version:** 1.1
- **Date:** 2026-12-12

## Context
The assistant depends on several external systems that are likely to change: the LLM
provider, the embedding model, the database, the analytics tool and the cloud host. The
business rules (how to retrieve, how to ground an answer, when to refuse because of
spend) must not be rewritten every time one of those changes. It also has to be easy to
test without network calls.

## Decision
Structure the backend in three rings:
- **Domain:** entities and pure rules (chunks, citations, cost calculation, budget checks). No I/O.
- **Application:** use cases (ask a question, ingest a document, start a session) that depend
  only on **ports** (Python `Protocol`s), e.g. `LLMPort`, `EmbeddingPort`, `RetrieverPort`,
  `ChatRepository`, `UsageLogRepository`, `AnalyticsPort`, `Clock`.
- **Adapters:** the implementations of those ports: the HTTP API (inbound), the database,
  the LLM gateway, analytics and email (outbound). They are wired together in one composition root.

Rule: nothing inside domain/application imports a framework or SDK. A unit test checks
this on every run: inner layers may import only the standard library and each other.

Folder layout, inside the backend package:
```
domain/                 entities and pure rules
application/            use cases + ports.py (the Protocols)
adapters/inbound/http/  the HTTP API
adapters/outbound/db/   Postgres, one module per port it implements
main.py                 composition root: the only module that knows every adapter
```

## Alternatives considered
- **Layered MVC / a plain web-framework app.** It is faster to start, but the LLM and database details
  leak into the business logic and tests need mocks everywhere.
- **LangChain/LlamaIndex as the backbone.** Its abstractions would become the architecture,
  and the retrieval logic would be hidden in a library instead of being ours to explain.

## Consequences
- Swapping the LLM provider, the database driver or the cloud host only touches adapters or config.
- Unit tests use in-memory fakes, so they are fast and deterministic.
- There is more boilerplate (ports + adapters + wiring). Keep ports small and named by what the domain needs.

## Open questions
- None for now.

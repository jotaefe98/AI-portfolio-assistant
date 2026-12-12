# Architecture Decision Records

- **Version:** 1.1

Each file records one decision: why we made it, what we rejected and what it costs us.
Status is **Proposed** until code proves the decision, then **Accepted**. Never
edit an accepted ADR to change the decision: write a new one that supersedes it.

**Versioning:** every doc has a `Version: X.Y`. Every change to a doc bumps it:
**X** for a big change (the decision or its meaning changes), **Y** for a small one
(wording, details, an answered open question). Big bumps reset Y to 0 (1.3 → 2.0).
Update the `Date` along with the version. Versions only start counting once a doc has
been committed: edits before its first commit stay at 1.0.

**Scope:** each ADR covers one topic only. When it touches another topic, it says which
topic to look for, e.g. "(look for *Infrastructure*)", instead of repeating its details.
Never refer to another ADR by number or file name: those can change. Cloud products are
named only in *Infrastructure*, model choices only in *LLM gateway*, the entities only in
*Data model*.

| #    | Topic | Decision | Status |
|------|-------|----------|--------|
| 0001 | **Hexagonal architecture** | [Hexagonal architecture (ports & adapters)](0001-hexagonal-architecture.md) | Proposed |
| 0002 | **Twelve-factor** | [Twelve-factor app](0002-twelve-factor-app.md) | Proposed |
| 0003 | **Datastore** | [PostgreSQL + pgvector as the only datastore](0003-postgres-pgvector.md) | Proposed |
| 0004 | **Retrieval** | [Custom hybrid retrieval with RRF](0004-hybrid-retrieval-rrf.md) | Proposed |
| 0005 | **LLM gateway** | [Gemini via LiteLLM, schema-enforced cited answers](0005-llm-gateway-structured-output.md) | Proposed |
| 0006 | **Telemetry** | [Per-call LLM telemetry + PostHog](0006-llm-telemetry-observability.md) | Proposed |
| 0007 | **Security** | [Passwordless allowlist auth, rate & spend breakers](0007-auth-and-circuit-breakers.md) | Proposed |
| 0008 | **Multi-tenancy** | [Multi-tenancy: one tenant per company + shared corpus](0008-multi-tenancy.md) | Proposed |
| 0009 | **Testing** | [Testing strategy by hexagonal layer](0009-testing-strategy.md) | Proposed |
| 0010 | **CI/CD** | [CI/CD: test and deploy every commit on main](0010-ci-cd.md) | Proposed |
| 0011 | **Git conventions** | [Monorepo and git conventions](0011-monorepo-git-conventions.md) | Proposed |
| 0012 | **Audience context** | [Audience context: per-company and per-user notes](0012-audience-context.md) | Proposed |
| 0013 | **Infrastructure** | [Infrastructure and hosting](0013-infrastructure-hosting.md) | Proposed |
| 0014 | **Data model** | [Core data model](0014-data-model.md) | Proposed |
| 0015 | **Repository hygiene** | [Public repo that never exposes sensitive data](0015-repository-hygiene.md) | Proposed |
| 0016 | **Frontend architecture** | [Ports and adapters in React, mobile first](0016-frontend-architecture.md) | Proposed |

New ADR: copy `template.md`, take the next number, give it a topic name, add a row here.
To find a topic mentioned in another doc, look it up in the Topic column.

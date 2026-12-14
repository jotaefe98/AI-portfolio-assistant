# Build plan

- **Version:** 1.18
- **Date:** 2026-12-14

The high-level, step-by-step route from an empty repo to a live assistant. Each step is
small enough to plan in detail on its own, and ends in something that can be verified.
It covers building the system only; writing the career and project content is not part of it.
The plan is mirrored as cards on Juan's planning board (link in the private context); this file is
the source of truth, and the board follows it.
The plan will change: versioning follows the same rules as the ADRs (look for the
versioning rules in the ADR index), and every change adds a line to the changelog below.

## How to use this plan (for people and agents)

- Work on **one step at a time**, in order, unless a step says it can run in parallel.
- Before starting a step: read the topics it lists (look them up in the ADR index), then
  write the detailed plan for that step. Detail lives in the step's PR(s), not here.
- A step is **done** when its *Done when* is true and merged into `main`. Then update its
  status here (a small version bump).
- **Keep the board in sync:** when a step's status changes here, move its card (TO-DO →
  IN-PROGRESS → DONE). When steps are added, removed or renamed, change the cards to match.
- If a step reveals that a decision must change, update or add the ADR first, then the plan.
- Statuses: `todo` · `in progress` · `done` · `dropped`.

## Steps

### 1. Repository foundations — `done`
Make the repo safe and conventional before any code lands.
- Local hooks: secret scan, commit-message format, basic hygiene checks. A short public `README.md`.
- Scan the full history, then make the repo public (free branch protection needs it).
- GitHub settings: squash-merge only, a rule on `main` (PRs only, no force-push or deletion),
  secret scanning with push protection. Required CI checks are added in step 3.
- **Topics:** Repository hygiene, Git conventions.
- **Done when:** a bad commit message and a fake secret are rejected locally, GitHub blocks a
  pushed fake secret, and a direct push to `main` is rejected.

### 2. Walking skeleton — `done`
The smallest thing that runs end to end locally, with the final shape.
- Monorepo layout (`backend/`, `frontend/`, `infra/`); hexagonal folders in the backend.
- Backend: health endpoint, config from env vars validated at startup.
- Frontend: a page that calls the health endpoint.
- `docker compose` with Postgres + pgvector.
- **Topics:** Hexagonal architecture, Twelve-factor, Datastore.
- **Done when:** `docker compose up` shows the frontend talking to the backend and the DB.

### 3. CI pipeline (checks only) — `done`
Every PR is checked before merge; deploy comes later.
- Path-filtered jobs: lint, type-check, unit and integration tests, secret scan, image build, PR-title check.
- **Topics:** CI/CD, Testing.
- **Done when:** a PR runs only the jobs for what it changed, and all must pass to merge.

### 4. Data model and tenant scoping — `done`
The tables and the rule "shared + your own tenant, never another".
- Migrations for the core entities; repositories that require a tenant.
- Row-Level Security enabled from the start.
- **Topics:** Data model, Multi-tenancy.
- **Done when:** integration tests prove tenant A cannot read tenant B's data and both see the shared corpus.

### 5. Metered model gateway — `done`
The only door to any model, and it always logs cost.
- LLM and embedding ports; LiteLLM adapter; usage logging with a versioned price table.
- **Topics:** LLM gateway, Telemetry.
- **Done when:** every model call writes a usage row with tokens, latency and USD cost, and unit tests run with a fake model.

### 6. Ingestion — `done`
Turn source documents into searchable chunks. Writing the source content itself is out of
scope for this plan: Juan provides it; this step only builds the pipeline (tested with fictional documents).
- Admin CLI command to ingest: chunk, embed (through step 5), store.
- **Topics:** Retrieval, Data model.
- **Done when:** a fictional shared document and a fictional tenant's job ad are ingested and visible in the DB.

### 7. Hybrid retrieval — `done`
Find the right chunks for a question.
- Vector search + full-text search, fused with RRF, scoped by tenant.
- A small eval set (question → expected chunks).
- **Topics:** Retrieval, Multi-tenancy.
- **Done when:** the eval set passes at an agreed hit rate.

### 8. Grounded answers with audience context — `done`
The core use case: ask a question, get a cited JSON answer.
- Prompt built from base rules + tenant and user notes + retrieved chunks + history.
- Schema-validated answers; citations must point to retrieved chunks; repair or refuse on failure.
- **Topics:** LLM gateway, Audience context.
- **Done when:** the ask endpoint returns valid cited answers, and tests show notes are never revealed.

### 9. Access, limits and spend breakers — `done`
Only invited people get in, and nobody can run up the bill.
- Magic-link login for allowlisted emails; session fixes the tenant.
- Admin CLI: add tenant, add user, set notes, archive tenant.
- Rate limits and spend caps (user, tenant, global), checked before any model call.
- **Topics:** Security, Multi-tenancy, Audience context.
- **Done when:** an unknown email gets nothing, and hitting a cap blocks the call before it is made.

### 10. Chat interface — `done`
What the hiring team actually sees.
- Login page, chat view, citations shown and linkable, clear limit/error messages.
- A new chat as the start screen (welcome card, suggested questions), a menu with past
  chats, settings. The API lists and reopens conversations, and answers keep their sources.
- **Topics:** Frontend architecture, LLM gateway (answer schema), Security.
- **Done when:** an allowlisted user can log in and hold a cited conversation locally.

### 11. Cloud infrastructure and continuous deploy — `done`
Repeatable deploys, everything as code.
- Terraform for the services in *Infrastructure*; remote state; federated CI credentials.
- On merge to `main`: build, tag by SHA, push, migrate, deploy straight to production (no staging).
- **Topics:** Infrastructure, CI/CD, Twelve-factor.
- **Done when:** merging a PR deploys it with no manual step, and redeploying an older SHA rolls back.

### 12. Observability and launch — `todo`
Make it visible, check it, open it to the first company.
- Product and LLM events to PostHog; a cost view per tenant.
- Post-deploy smoke checklist; ingest Juan's content and onboard the first real tenant and users.
- **Topics:** Telemetry, Testing, Audience context.
- **Done when:** the first invited user can use it, and their cost shows up per call.

### Later (phase 2, not scheduled)
Prompt-injection guardrails and output filters · retrieval and answer evals in CI ·
an admin web page · proving portability by deploying to a second cloud.

## Changelog
- **1.0** (2026-12-12): first version.
- **1.1** (2026-12-12): step 1 detailed; its *Done when* no longer depends on CI (step 3).
- **1.2** (2026-12-12): step 1 done.
- **1.3** (2026-12-12): step 2 in progress.
- **1.4** (2026-12-12): step 2 done.
- **1.5** (2026-12-12): step 3 in progress.
- **1.6** (2026-12-12): step 3 done.
- **1.7** (2026-12-12): step 4 in progress.
- **1.8** (2026-12-12): step 4 done, step 5 in progress.
- **1.9** (2026-12-12): step 5 done, step 6 in progress.
- **1.10** (2026-12-12): step 6 done, step 7 in progress.
- **1.11** (2026-12-12): step 7 done, step 8 in progress.
- **1.12** (2026-12-12): step 8 done, step 9 in progress.
- **1.13** (2026-12-12): step 9 done. Login links are sent by Juan himself (no email provider).
- **1.14** (2026-12-12): step 10 in progress; frontend architecture and design decided.
- **1.15** (2026-12-12): step 10 done.
- **1.16** (2026-12-12): step 10 scope reworded: no home page; a new chat is the start screen and a menu drawer holds past chats.
- **1.17** (2026-12-14): step 11 in progress.
- **1.18** (2026-12-14): step 11 done: merges deploy on their own, and redeploying an older SHA rolls back.

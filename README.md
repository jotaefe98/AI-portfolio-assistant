# AI Portfolio Assistant

An AI assistant that knows one engineer's career and projects. It walks a hiring team through
that career and explains the stack and the technical decisions behind the assistant itself.
The system is its own exhibit: how it is built is part of the pitch.

Each company is a separate tenant: invited people see the shared career material plus their own
company's documents, never another company's. Every model call is metered, answers are grounded in
cited sources, and spend limits are checked before any call is made.

> **Status:** early. See the [build plan](docs/plan.md) for what exists and what comes next.

## Stack

React · FastAPI (Python) · PostgreSQL + pgvector · Gemini via LiteLLM · PostHog ·
containers on Google Cloud, portable to other providers · Terraform · GitHub Actions.

## How it is designed

Every major decision is written down as an Architecture Decision Record: the context, the
decision, the alternatives and the trade-offs. Start at the [ADR index](docs/adr/README.md).
Highlights: hexagonal architecture, twelve-factor config, hybrid retrieval (vector + full-text
with Reciprocal Rank Fusion), per-call cost telemetry, and multi-tenancy enforced down to
Postgres Row-Level Security.

## Repository layout

```
backend/    API service (Python, FastAPI), hexagonal: domain / application / adapters
frontend/   web app (React, TypeScript, Vite), served by nginx in its container
infra/      infrastructure as code (Terraform), from the deploy step onwards
docs/       build plan and architecture decisions
scripts/    local helpers (laggy mode)
```

## Run it locally

Needs Docker. Starts Postgres, the backend and the frontend from the same images used in production:

```bash
docker compose up --build
```

Then open <http://localhost:5173> for Jotabot, or <http://localhost:5173/status> to see the
backend and the database as ok. The API is on
<http://localhost:8000> (`/health`, `/health/ready`, and `/api/login`, `/api/me`, `/api/ask`,
`/api/logout`, `/api/chats`, which need a login).

Access is by invitation: add a person to a company (tenant), then create a login link
(it works on any of their devices for a week) and send it to them yourself. The examples are fictional:

```bash
docker compose run --rm admin user add alex@example.test --tenant "Example Co" --name Alex --note "Engineering manager."
```

```bash
docker compose run --rm admin login-link alex@example.test
```

Other access commands: `user note`, `tenant archive` (ends access at once).

**Dev mode:** the local setup opens the app already signed in as `alex@example.test` (add
that person first, as above), so no login link is needed. It is on only in `compose.yaml`;
the API refuses to start with it when cookies are HTTPS-only. To test the real login flow,
remove `DEV_LOGIN_EMAIL` and `DEV_LOGIN` there.
Rate limits and spend caps come from `LIMIT_*` env vars (see `.env.example`).

## Working on it

One-time setup after cloning, to enable the local guardrails (secret scan, commit-message format):

```bash
pip install pre-commit && pre-commit install
```

Admin CLI (create tenants, ingest documents), from the same image as the API. Ingesting
calls the embedding model, so it needs `GEMINI_API_KEY` in `.env`. The examples are fictional:

```bash
docker compose run --rm admin tenant create "Example Co"
```

```bash
docker compose run --rm admin ingest /examples/corpus
```

```bash
docker compose run --rm admin ingest /examples/tenants/example-co --tenant "Example Co"
```

Measure retrieval on the example eval set (calls the embedding model once per question):

```bash
docker compose run --rm admin eval-retrieval /examples/eval/retrieval.json --tenant "Example Co"
```

Backend checks (needs [uv](https://docs.astral.sh/uv/)), from `backend/`. Integration tests need
`TEST_DATABASE_URL` and `TEST_MIGRATION_DATABASE_URL` (see `.env.example`) and the compose
database running. They use their own database, `portfolio_test`, which they may wipe; they
refuse to run against any database whose name does not end in `_test`. A local database
volume created before `portfolio_test` existed needs it once (or `docker compose down -v`,
which deletes local data):

```bash
docker compose exec -T db psql -U postgres -f /docker-entrypoint-initdb.d/02-test-database.sql
```


```bash
uv run ruff check . && uv run mypy && uv run pytest
```

Live model tests call the real provider and cost tokens, so they are opt-in. They need the
model settings and the provider key from `.env`:

```bash
set -a && . ../.env && set +a && RUN_LIVE_MODEL_TESTS=1 uv run pytest -m live
```

**Live reload (frontend):** start the dev server, which runs from the source files, then
open <http://localhost:5174>. Saved changes show at once, with no rebuild:

```bash
docker compose --profile dev up -d frontend-dev
```

The plain `docker compose up` keeps serving the built frontend on port 5173, the same image
that is deployed.

Frontend checks, from `frontend/`:

```bash
npm ci && npm run lint && npm run typecheck && npm test
```

Commits follow [Conventional Commits](https://www.conventionalcommits.org/) (`type(scope): summary`);
every change reaches `main` through a squash-merged pull request.

### Testing with cloud-like latency

Locally the database answers in well under a millisecond, which hides problems that only
appear after a deploy. Laggy mode sends the API's database traffic through
[Toxiproxy](https://github.com/Shopify/toxiproxy), which adds delay to every reply:

```bash
scripts/laggy.sh on cross-region
```

Presets: `same-region` (4 ms), `cross-region` (40 ms), `far` (120 ms) and `outage` (the
database is unreachable). Switch with `scripts/laggy.sh preset far`, and go back to a
direct database with `scripts/laggy.sh off`. For lag between the browser and the API, use
the browser's network throttling (Chrome DevTools, Network, "Slow 4G").

An integration test also counts the database round trips one question makes, against a
budget, so a change that adds queries fails before it is felt as lag
(`tests/integration/test_round_trips.py`).

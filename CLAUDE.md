# AI-portfolio-assistant

- **Version:** 1.3

An AI assistant that knows Juan Canales's career and projects. It walks a hiring team
through that career and explains the stack and the technical decisions behind the
assistant itself. The system is its own exhibit: the way it is built is part of the pitch.

## Why it exists

It is Juan's portfolio for **any company** he applies to. He allowlists each person
himself. Each company is a **tenant**, which keeps its data apart. Each person has a note,
written by Juan, saying who they are and why they are asking, so answers are tailored to
that person; the assistant knows only their name and that note, never the company (look
for *Audience context*). Which companies are
tenants is private: see `CLAUDE.local.md`.

The skills it should show: backend services and APIs, cloud containers that move between
providers, model calls in production with costs and spend limits visible, and client-data
separation. Every major decision should show one of those and be easy to explain in an
interview. Company material (job ads, notes) lives in `_private/` (gitignored) and in
the database, **never in the repo**.

When a decision is in doubt, prefer the option that is **simple, verifiable and
explainable** over the clever one.

## Stack

React (frontend) · FastAPI (backend, Python) · PostgreSQL + pgvector · Gemini via
LiteLLM · PostHog · containers, hosted on Google Cloud and portable to other providers
(hosting details: look for *Infrastructure*).

## Rules that every change must follow

1. **Hexagonal.** Domain and application code never import FastAPI, SQLAlchemy,
   LiteLLM, PostHog or any SDK. They depend on ports (interfaces); adapters implement them.
2. **Twelve-factor.** All config comes from env vars. No provider-specific code outside an
   adapter. The app runs the same locally (docker compose) and in the cloud.
3. **Tenant scoping.** Tenant = company. Every query is scoped to the asker's tenant. Content
   is either shared (career, projects: `tenant_id` NULL) or owned by one tenant; a user sees
   shared + their own tenant, never another tenant's. No query without a tenant scope.
4. **Every model call is metered.** Every LLM and embedding call goes through the LLM port and
   logs tokens, latency and USD cost to `llm_usage_logs`, with no exceptions.
5. **Answers are grounded.** The assistant returns schema-validated JSON with citations to
   retrieved chunks. It does not return free text without sources.
6. **Spend and rate limits are enforced before the call**, not after.
7. **Tests by layer:** domain logic gets unit tests with fake adapters, and adapters get
   integration tests against real Postgres.
8. **Git conventions.** Commits: `type(scope): summary` (Conventional Commits). Branches:
   `type/short-description`. Every change goes through a PR, squash-merged into `main`;
   never push to `main` directly. Details: look for *Git conventions*.
9. **Context notes steer, never surface.** Tenant and user notes shape the answer but are
   never quoted, cited or revealed to the user. Write them as if the person could read them.
10. **This repo is public.** Never commit secrets, env files, Terraform state or tfvars, company
    material, real people's data or anything from `_private/`. Examples and seed data are
    fictional. Private context goes in `CLAUDE.local.md` (gitignored). Details: look for
    *Repository hygiene*.
11. **Never delete data, flag it.** Deleting something marks it (`deleted_at`, a status,
    an end time) and every query then treats it as gone; the rows stay. A real deletion
    happens only when Juan asks for that case explicitly. Agreed exception: re-ingesting a
    document replaces its search chunks. Details: look for *Data model*.

## Where to find more (read only when relevant)

- `docs/plan.md` is the step-by-step build plan. Check it to know which step is current,
  and follow its "How to use" rules when starting or finishing a step.

- `docs/adr/` has one file per decision: context, decision, alternatives, consequences. The index is in
  `docs/adr/README.md` (topics are listed there). Read the ADR before touching that area. Write a new ADR
  when a decision changes or a new one is made.
- **Docs stay scoped.** Each ADR covers one topic. To mention another topic, say what to
  look for (e.g. "look for *Infrastructure*"); never copy its details, and never cite an ADR
  by number or file name.
- **Docs are versioned `X.Y`.** Any change to `CLAUDE.md` or an ADR bumps its version: X for a
  big change, Y for a small one (rules in `docs/adr/README.md`). No bumps before a doc's
  first commit.
- Private context (current tenants, planning board, job ads): `CLAUDE.local.md` and `_private/`.

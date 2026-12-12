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

## Working on it

One-time setup after cloning, to enable the local guardrails (secret scan, commit-message format):

```bash
pip install pre-commit && pre-commit install
```

Commits follow [Conventional Commits](https://www.conventionalcommits.org/) (`type(scope): summary`);
every change reaches `main` through a squash-merged pull request.

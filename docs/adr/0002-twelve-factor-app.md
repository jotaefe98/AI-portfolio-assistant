# 0002. Twelve-factor app

- **Status:** Proposed
- **Version:** 1.0
- **Date:** 2026-12-12

## Context
The app must run the same on a laptop and in any cloud, and move between providers
without code changes. The twelve-factor methodology (https://12factor.net/) is a known
set of rules for exactly that. Where it runs today is decided in the *Infrastructure* ADR.

## Decision
Follow all twelve factors:

1. **Codebase:** one repo, many deploys (look for *Git conventions*).
2. **Dependencies:** declared explicitly and locked; nothing relies on system-wide packages.
3. **Config:** everything that varies between deploys comes from env vars and is validated at startup.
4. **Backing services:** the database, LLM provider, analytics and email are attached
   resources, reached by URL or credentials from config and swappable without code changes.
5. **Build, release, run:** strictly separate. A build makes an immutable image; a release
   is that image plus config; run starts it.
6. **Processes:** stateless. All state lives in backing services.
7. **Port binding:** each service is self-contained and exposes HTTP on a port from config.
8. **Concurrency:** scale out by running more processes, not bigger ones.
9. **Disposability:** fast start-up and graceful shutdown.
10. **Dev/prod parity:** local dev runs the same images and the same backing-service types as production.
11. **Logs:** written to stdout as structured events; the environment collects them.
12. **Admin processes:** one-off tasks (migrations, ingestion, the admin CLI) run as separate
    processes from the same image and config.

## Alternatives considered
- **Provider-specific setup (config files baked into images, platform-only features in the code).**
  It is quicker at first, but it ties the app to one environment.

## Consequences
- Moving providers means changing config and deploy setup, not code.
- Provider-only features can only be used behind an adapter (look for *Hexagonal architecture*).

## Open questions
- None for now.

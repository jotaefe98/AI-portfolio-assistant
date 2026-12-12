# 0007. Passwordless allowlist auth, rate limits and spend circuit breakers

- **Status:** Proposed
- **Version:** 1.1
- **Date:** 2026-12-12

## Context
The app is public-facing but meant for a small audience: people at the companies Juan
applies to, whom he allowlists himself. Each question costs money. An open endpoint is a
wallet with no lock on it.

## Decision
- **Auth:** passwordless (magic link by email) and only for emails in `allowed_users`.
  Unknown emails get the same generic response (no account enumeration).
- **No endpoint that costs money is served without a login method.** The ask endpoint is
  only mounted when the app is given a way to identify the user; the tenant and user come
  from that identity, never from the request body.
- **Each allowed user belongs to one tenant (company).** Logging in fixes the tenant for the
  whole session; it is never taken from the request body. Access can expire
  (`expires_at`) and ends when the tenant is archived (look for *Multi-tenancy*).
- **Juan manages access** with a small admin CLI (add tenant, add user, ingest a tenant's
  documents). An admin web page can come later.
- **Rate limits** per user and per IP (e.g. N questions/minute), checked before any model call.
- **Spend circuit breakers:** caps per user, per tenant and globally (daily/monthly), computed from
  `llm_usage_logs`. When a cap is hit, the breaker opens and returns a clear message;
  no model call is made.
- **Scoped agency:** the assistant can only read its own knowledge base. It has no tools that
  write, send or browse.
- **Baseline hardening:** strict CORS allowlist, security headers, and GDPR data minimisation
  (store only what is needed, with a defined retention policy).
- **Input/output guardrails** (prompt-injection checks, output filters) come in phase 2.

## Alternatives considered
- **Open/anonymous access.** This means unbounded cost and abuse.
- **Passwords or OAuth.** Passwords are more friction and more to secure for a tiny audience. OAuth could come later.

## Consequences
- We need an email-sending adapter (behind a port) for magic links.
- Limits are checked in the application layer, so they apply whatever the entry point.

## Open questions
- Email provider for magic links.
- Session token format (signed cookie vs JWT) and expiry.
- Exact limits and cap values.

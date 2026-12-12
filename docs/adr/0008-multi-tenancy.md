# 0008. Multi-tenancy: one tenant per company, plus a shared corpus

- **Status:** Proposed
- **Version:** 1.0
- **Date:** 2026-12-12

## Context
The portfolio is shown to several companies at once. Each company has its own job ad and
context, which must never leak to another company. The career and project material is the
same for everyone. Separating clients' data is also a skill most backend and AI roles
value (access control, enterprise security reviews), so the system should show it for real.

## Decision
- **A tenant is a company or opportunity** (e.g. one company's hiring process). Users belong to one tenant.
- **Content has two scopes:**
  - *Shared:* `tenant_id` is NULL (career, projects). Visible to every tenant.
  - *Tenant-owned:* `tenant_id` set (job ad, company notes, sessions, messages, usage logs).
    Visible only to that tenant.
- **Read rule:** a user sees shared content plus their own tenant's, nothing else.
- The tenant is resolved from the authenticated user and passed explicitly into use cases.
  Repositories require it; there is no "unscoped" query method.
- **Defence in depth:** Postgres Row-Level Security enforces the same read rule inside the
  database, using the tenant set for each request: shared or own tenant for documents, own
  tenant only for sessions, messages and logs.
- **Lifecycle:** when a hiring process ends, the tenant is archived (users lose access).
  Deleting it removes its users, documents, sessions and messages. Usage logs are kept
  for cost history with the user reference removed.

## Alternatives considered
- **Schema-per-tenant or DB-per-tenant.** It gives stronger isolation but makes migrations and ops heavier. Too much for now.
- **A special "shared" tenant row instead of NULL.** It works, but NULL makes "shared" explicit
  in queries and RLS policies, and avoids a fake tenant that every user would need access to.
- **No tenancy, one deployment per company.** It is more to run, and it would not show the skill.

## Consequences
- Every new table/query must carry a tenant scope, and reviews should check this.
- Tests must include "tenant A cannot see tenant B's documents, sessions or notes" and
  "both tenants see the shared corpus".

## Open questions
- Whether to enable RLS from day one or after the first deploy.
- Whether Juan himself gets an "owner" tenant for testing and demos.

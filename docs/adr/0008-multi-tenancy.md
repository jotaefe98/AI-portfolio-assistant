# 0008. Multi-tenancy: one tenant per company, plus a shared corpus

- **Status:** Proposed
- **Version:** 1.4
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
- **In the code:** the tenant travels as a `TenantScope` value. Every repository method takes
  one, and no "all tenants" scope exists, so an unscoped query does not type-check.
  Repositories filter by tenant in their own queries too, so the rule holds twice: in the
  code and in the database.
- **Not found and not yours look the same:** asking for another tenant's document, or
  starting a session for another tenant's user, answers exactly as if it did not exist.
- **Defence in depth:** Postgres Row-Level Security enforces the same read rule inside the
  database, using the tenant set for each request: shared or own tenant for documents, own
  tenant only for sessions, messages and logs. RLS is on from the first migration.
- **How RLS is made real:**
  - Two database roles. The *owner* owns the tables and runs migrations and the admin CLI;
    RLS does not apply to it. The *app* role is the only one the API uses; it cannot bypass RLS.
  - The API sets the tenant per transaction (`app.tenant_id`), read by `app_current_tenant()`.
    Not set means no tenant: only shared documents are visible (fail closed). The setting
    ends with the transaction, so a pooled connection never carries a tenant into the next
    request (tested).
  - The app role writes only what a tenant creates (sessions, messages, usage logs), and
    only for its own tenant. Tenants, users and documents are written by the admin CLI.
  - Consistency is enforced by the database too: a chunk always takes its document's
    tenant (a trigger), and sessions and messages reference their user or session
    together with the tenant (composite foreign keys), so they cannot cross tenants.
  - A test fails if any table is created without RLS.
- **Lifecycle:** when a hiring process ends, the tenant is archived (users lose access).
  Deleting it removes its users, documents, sessions and messages. Usage logs are kept
  for cost history with the user reference removed (their tenant reference has no
  foreign key for that reason).

## Alternatives considered
- **Schema-per-tenant or DB-per-tenant.** It gives stronger isolation but makes migrations and ops heavier. Too much for now.
- **A special "shared" tenant row instead of NULL.** It works, but NULL makes "shared" explicit
  in queries and RLS policies, and avoids a fake tenant that every user would need access to.
- **No tenancy, one deployment per company.** It is more to run, and it would not show the skill.

- **Crossing the boundary on purpose.** A few reads must happen before the tenant is known
  or across all tenants: redeeming a login link, recognising a login session, and summing
  spend for the global cap (look for *Security*). Each is a narrow database function owned
  by the owner role (`SECURITY DEFINER`) that returns only its one answer: a user and tenant
  for a valid token hash, or a single total. The API's role has no access to the token
  tables themselves.

## Consequences
- Every new table/query must carry a tenant scope, and reviews should check this.
- Tests must include "tenant A cannot see tenant B's documents, sessions or notes" and
  "both tenants see the shared corpus".

## Open questions
- Whether Juan himself gets an "owner" tenant for testing and demos.

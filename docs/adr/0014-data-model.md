# 0014. Core data model

- **Status:** Proposed
- **Version:** 1.8
- **Date:** 2026-12-12

## Context
Several decisions shape the data (look for *Multi-tenancy*, *Audience context*, *Retrieval*
and *Telemetry*). They need one place where the entities and their relationships are described.

## Decision
Core entities and relationships:

- **tenants:** one per company or hiring process. Holds its name and a status (active, archived). Its old `context_note` column is kept but no longer read (look for *Audience context*).
- **allowed_users:** belongs to one tenant. Holds the email, display name, user context note (look for *Audience context*) and an access expiry.
- **login_tokens:** login links of a user. Only the token's hash is stored, with an expiry,
  how many devices it signed in and when it last did (look for *Security*).
- **auth_sessions:** login sessions of a user, also stored as a token hash, with an expiry
  and when they ended. Neither table has a tenant: the user's tenant is looked up through
  the user, on every request.
- **documents:** source material. Either shared (no tenant) or owned by one tenant (look for *Multi-tenancy*).
  It has a kind: career, project, job ad or company. This generalises the brainstorm's
  `projects` table: a project is one kind of document.
- **document_chunks:** belong to a document. Hold the text, its embedding and its full-text
  index (look for *Retrieval*). They carry the document's tenant scope so retrieval can filter without a join.
- **chat_sessions:** belong to a user and that user's tenant. A person can delete their own
  chats, which only sets `deleted_at`: the chat is never listed, opened or continued again,
  but the session and its messages stay. The API's role may update a session of its own
  tenant, and a trigger allows only that one change, once (no moving a chat to another
  person or company, no undelete). The API deletes no rows.
- **chat_messages:** belong to a session, and carry its tenant. The last few are sent with
  each question as conversation history. An assistant message also keeps a snapshot of
  its answer: whether the sources held it, its confidence, and the sources it cited
  (document title and kind, source name, the section and its text, exact quote), so a
  reopened chat shows what was shown then. Answers saved before the kind and section were
  kept have none, and show the quote alone.
  A chat's title is its first question; it is not stored.
- **llm_usage_logs:** one per model call, linked to the session, user and tenant. Fields as in
  the *Telemetry* ADR. The tenant is empty for calls made for shared content (e.g. embedding
  career documents). Logs outlive the tenant, user and session they describe (look for
  *Multi-tenancy*), and a deleted chat keeps its link to them, so its cost still counts
  against the spend limits.

**Nothing is deleted, only flagged.** Deleting marks a row (`deleted_at` on chats, `status`
on tenants, `ended_at` on login sessions) and every query treats it as gone; the row stays.
A real deletion is made only when it is decided explicitly for that case. The one agreed
exception: re-ingesting a document deletes and rebuilds its chunks. They are only a search
index cut from the source file, and past answers keep their own copy of what they cited.

This doc describes entities and relationships, not every column. The database
migrations are the source of truth for columns and types (look for *Datastore*).

## Alternatives considered
- **Listing every column here.** It would go out of date with each migration.

## Consequences
- A new entity or a changed relationship means updating this doc. Adding a column does not.

## Open questions
- None for now.

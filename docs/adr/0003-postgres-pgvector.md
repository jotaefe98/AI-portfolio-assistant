# 0003. PostgreSQL + pgvector as the only datastore

- **Status:** Proposed
- **Version:** 1.2
- **Date:** 2026-12-12

## Context
We need relational data, vector search and full-text search. More datastores mean more
things to deploy, secure, back up and migrate. The entities themselves are described in the *Data model* ADR.

## Decision
Use a single PostgreSQL database for everything:
- relational data;
- vector similarity search through the `pgvector` extension;
- full-text search through native `tsvector`.

Details:
- **Vector index: HNSW** with cosine distance. It needs no training step and is accurate
  at this corpus size.
- **Full-text search uses the `english` configuration** (word stemming), because all
  content is in English. The `tsvector` is a generated column, so Postgres keeps it in sync.
- **The schema is managed by Alembic migrations written by hand in SQL**, not generated
  from models. Row-Level Security policies, functions, triggers and special indexes must be
  explicit and reviewed, and autogeneration does not handle them. Migrations run as a
  separate admin process (look for *Twelve-factor*), as the table owner. A test checks that
  they go down and up cleanly. The code keeps its own table definitions for building
  queries; a drift test fails if they ever disagree with the migrated database. That
  comparison is a check only, never used to generate migrations.

## Alternatives considered
- **A dedicated vector DB (Pinecone, Qdrant, Weaviate).** It would add another service and
  vendor, and the corpus (one person's career plus a few job ads) is small, so it gives no real gain.
- **Elasticsearch/OpenSearch for full-text.** Same problem: an extra system for something Postgres does natively.

## Consequences
- There is one backup, one migration tool and one connection pool.
- Hybrid search is a single SQL query, so it stays transactional and consistent.
- Any hosting we pick must offer Postgres with pgvector (look for *Infrastructure*).

## Open questions
- None for now.

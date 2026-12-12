# 0003. PostgreSQL + pgvector as the only datastore

- **Status:** Proposed
- **Version:** 1.0
- **Date:** 2026-12-12

## Context
We need relational data, vector search and full-text search. More datastores mean more
things to deploy, secure, back up and migrate. The entities themselves are described in the *Data model* ADR.

## Decision
Use a single PostgreSQL database for everything:
- relational data;
- vector similarity search through the `pgvector` extension;
- full-text search through native `tsvector`.

## Alternatives considered
- **A dedicated vector DB (Pinecone, Qdrant, Weaviate).** It would add another service and
  vendor, and the corpus (one person's career plus a few job ads) is small, so it gives no real gain.
- **Elasticsearch/OpenSearch for full-text.** Same problem: an extra system for something Postgres does natively.

## Consequences
- There is one backup, one migration tool and one connection pool.
- Hybrid search is a single SQL query, so it stays transactional and consistent.
- Any hosting we pick must offer Postgres with pgvector (look for *Infrastructure*).

## Open questions
- Vector index type: HNSW vs IVFFlat (HNSW is likely; the corpus is small).
- Full-text language config (English? Spanish too?).

# 0004. Custom hybrid retrieval with Reciprocal Rank Fusion

- **Status:** Proposed
- **Version:** 1.1
- **Date:** 2026-12-12

## Context
The assistant answers questions about career, projects and the asking company's job offer. Some
questions are semantic ("what did you do with data pipelines?") and others are
keyword-exact ("FastAPI", "XLIFF", a company name). Pure vector search misses exact terms,
and pure keyword search misses paraphrases. The brainstorm says: build the pipeline
ourselves.

## Decision
Build our own retrieval pipeline:
1. **Ingest:** chunk the source documents, embed them (embedding model: look for *LLM gateway*) and store the text, vector and `tsvector`.
   - **Source format:** one Markdown file per document, with a small header (`kind`, `title`).
     Ingested with the admin CLI, as shared content or for one tenant.
   - **Chunking:** one chunk per section (heading plus text); a section longer than about
     1,200 characters (~300 tokens) is split at paragraph, then sentence, boundaries. No
     overlap: sections are self-contained. Each chunk starts with the document title and its
     heading path, so it makes sense on its own and the embedding carries that context.
   - **Re-ingesting** a file updates the same document and replaces all its chunks at once.
     An unchanged file (same content hash) is skipped, so it is not embedded or paid for again.
   - Documents and queries are embedded with different task types (look for *LLM gateway*).
2. **Query:** search only the shared corpus plus the asker's own tenant (look for *Multi-tenancy*), and run in parallel (a) cosine-similarity search on pgvector and (b) `tsvector` full-text search (`ts_rank`).
3. **Fuse** the two ranked lists with Reciprocal Rank Fusion: `score = Σ 1 / (k + rank)`, with k = 60.
4. Pass the top-N chunks, with their IDs, to the LLM as context for cited answers (look for *LLM gateway*).

## Alternatives considered
- **Vector-only.** It is simpler, but weak on names, acronyms and tech terms, which make up most portfolio questions.
- **A framework retriever (LangChain/LlamaIndex).** It works, but it is a black box, and explaining the pipeline is the point.
- **A cross-encoder reranker.** It might be better quality but adds another model and more cost. It can be added later behind a port.

## Consequences
- RRF needs no score normalisation between the two searches; it only uses ranks.
- We own chunking, which affects quality, so it needs an evaluation set.

## Open questions
- A small retrieval eval set (question → expected chunks) to tune k and top-N.

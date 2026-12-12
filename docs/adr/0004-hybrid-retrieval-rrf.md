# 0004. Custom hybrid retrieval with Reciprocal Rank Fusion

- **Status:** Proposed
- **Version:** 1.0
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
- Chunk size/overlap and source format (Markdown files per project?).
- A small retrieval eval set (question → expected chunks) to tune k and top-N.

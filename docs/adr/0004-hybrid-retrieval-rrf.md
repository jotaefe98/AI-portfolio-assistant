# 0004. Custom hybrid retrieval with Reciprocal Rank Fusion

- **Status:** Proposed
- **Version:** 1.4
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
   Each search contributes its top 20 candidates. Keyword search matches *any* of the
   question's words (stop words dropped, English stemming), ranked by `ts_rank`: requiring
   every word would find almost nothing for questions in natural language.
4. Pass the top-N chunks (6), with their IDs, to the LLM as context for cited answers (look for *LLM gateway*).
5. **Evaluate** with an eval set of questions, each with the document and phrase that must
   come back. The bar: hybrid search finds the right chunk in its top 5 (hit@5) for at least
   **90%** of questions. The admin CLI runs it (`eval-retrieval`) and also reports hit@1 and
   each search alone, so the effect of fusion is measured, not assumed.

- **Short follow-ups:** a question of 8 words or fewer is searched twice, on its own and
  together with the previous exchange, and all four rankings are fused. With the exchange,
  "yes please" finds the topic it agrees to; on its own, a short but complete question
  ("tell me about the stack of la velada") still finds its answer when the previous answer
  was a long list about other things, which had pushed the right chunk out of the top 5.
  Longer questions are searched only as they are. Still one embedding call (two texts).

**First measurement** (fictional example documents, 14 questions, 17 chunks): hit@5 is 100%
for hybrid and for meaning-only search, 86% for keywords only. At hit@1, meaning-only (79%)
beats hybrid (71%): on paraphrased questions keyword matches add noise, and this tiny corpus
has few cases where meaning search misses. Fusion is kept as decided, because exact names and
tools are most portfolio questions; it is re-measured on the real content, where weighting the
two searches is the first thing to try.

## Alternatives considered
- **Vector-only.** It is simpler, but weak on names, acronyms and tech terms, which make up most portfolio questions.
- **A framework retriever (LangChain/LlamaIndex).** It works, but it is a black box, and explaining the pipeline is the point.
- **A cross-encoder reranker.** It might be better quality but adds another model and more cost. It can be added later behind a port.

## Consequences
- RRF needs no score normalisation between the two searches; it only uses ranks.
- We own chunking, which affects quality, so it needs an evaluation set.

## Open questions
- Re-run the eval on the real career content, with more exact-term questions, before tuning
  k, top-N or per-search weights.

# 0012. Audience context: tailoring answers to the company and the person asking

- **Status:** Proposed
- **Version:** 1.5
- **Date:** 2026-12-12

## Context
The same career can be told in many ways. A project lead hiring for a backend role, a CTO
and an HR screener care about different things. Because Juan allowlists every user
himself, he knows who each person is and why they are asking, and the assistant should
use that. This context must not leak: not to other companies, and not back to the person
it describes.

## Decision

**Two context notes**, both written by Juan when he grants access:
- **Tenant note** (`tenants.context_note`): who the company is, the role, what they seem to
  value. Example (fictional): *"Example Co, a logistics start-up. Backend engineer, some
  frontend. Cares about reliability, cost visibility and clean APIs."*
- **User note** (`allowed_users.context_note`): who this person is and why they are asking.
  Example (fictional): *"Alex, product manager, background in design. Reviewing my
  application; likely wants the big picture and product judgement more than code detail."*

**How a prompt is built** for every question:
1. Base instructions: who is asking (the person's name and company), the topics in scope
   (the candidate's career and projects, and this assistant's own design), the rules, and
   the answer schema from the *LLM gateway* ADR.
2. Tenant note + user note: always injected directly, not retrieved (they are short and
   must always apply).
3. Retrieved chunks from the shared corpus + this tenant's documents (look for *Retrieval* and *Multi-tenancy*), with
   chunk IDs for citations.
4. The last 20 messages of the chat, then the question. The chat tells the user that it
   remembers that many.

Longer company material (the full job ad) is ingested as tenant-owned documents and
reached through retrieval, not pasted into every prompt.

**Rules for the notes:**
- They go in the system message, apart from the conversation, which is untrusted user input.
- **Output check:** an answer that repeats any 6 consecutive words of a note (case and
  punctuation ignored) is rejected like any invalid answer: one repair, then the safe
  fallback. This catches copying; the rules in the prompt cover paraphrase.
- They **steer, never surface**: the assistant uses them to choose emphasis, depth, tone and the closing call to action,
  but never quotes, paraphrases, cites or confirms them. Citations may only point to
  retrieved chunks. If asked "what do you know about me?", it answers with the name and
  company the user logged in with, nothing more.
- Keep them short (a few sentences, capped in length) and factual. Write them as if the
  person could read them.
- Store only name, role and purpose. No personal details beyond what is needed (GDPR data
  minimisation, look for *Security*). They are deleted with the user or tenant (look for *Multi-tenancy*).
- Notes are trusted input (written by Juan). User messages are untrusted and cannot
  change or reveal them.

**Managing them:** the admin CLI (look for *Security*) sets and edits notes. Company source material stays in
`_private/` and is loaded into the database; it is never committed.

## Alternatives considered
- **One generic assistant for everyone.** It is simpler, but loses the main advantage of an allowlist: knowing the audience.
- **Retrieving the notes like any other document.** They could then miss the top-N, or be
  cited and shown to the user. Direct injection is reliable and keeps them out of citations.
- **Notes in config files in the repo.** The repo is public; notes about real people must not be in it.

## Consequences
- The same question gets different answers for different audiences, which makes it a good demo.
- Prompts grow by two short notes per call; the cost is small but is logged like everything else (look for *Telemetry*).
- We need tests (or eval cases) checking that the assistant does not reveal note contents,
  including under prompt-injection attempts.

## Open questions
- Whether to log which note version was used for each answer (useful for debugging tone).
- Exact length cap for notes. (1,000 characters for now, enforced by the database.)
- Asked "what do you know about me?", the model sometimes answers about the candidate instead
  of with the person's name and company. Safe, but worth a prompt refinement.

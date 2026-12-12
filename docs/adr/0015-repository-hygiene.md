# 0015. Repository hygiene: a public repo that never exposes sensitive data

- **Status:** Proposed
- **Version:** 1.2
- **Date:** 2026-12-12

## Context
The repository is public: it is part of the portfolio. The system it describes handles
secrets (API keys, database credentials), company material (job ads, context notes) and
data about real people (allowed users, their questions). Anything pushed to a public repo
must be treated as exposed forever, even if it is deleted later.

## Decision

**Never committed:**
- secrets of any kind: API keys, passwords, tokens, private keys, service-account files;
- env files (`.env`, `.env.*`); only `.env.example` with placeholder values is committed;
- Terraform state, plans and variable files, which can hold secrets;
- company material: job ads, tenant and user context notes, anything from `_private/`;
- real people's data: emails, names in notes, chat logs, database dumps;
- private context for Claude Code (`CLAUDE.local.md`).

**Where those live instead:**
- secrets: the cloud secret store, injected as env vars (look for *Infrastructure*);
- company material and notes: `_private/` locally, then the database (look for *Audience context*);
- private Claude Code context: `CLAUDE.local.md` (loaded automatically, gitignored).

**Examples, fixtures and seed data are fictional.** No real company or person appears in
docs, tests or seed data. Juan's own career content is the exception, since it is the point
of the portfolio.

**Guardrails, from the earliest point to the latest:**
1. `.gitignore` covers all the file types above.
2. A pre-commit hook (gitleaks) blocks commits that contain secrets; smaller hooks block
   private keys and large files.
3. CI runs the same secret scan on every pull request and every merge to `main`, over the
   full git history, not only the new commits (look for *CI/CD*).
4. GitHub secret scanning with push protection is enabled on the repository.
5. Commits use the GitHub no-reply email, so no personal email appears in the history.

**If a secret is ever pushed:** treat it as compromised. Revoke and rotate it first,
then remove it from the history. Deleting the file alone is not enough.

## Alternatives considered
- **A private repo.** It is safer by default, but the portfolio has to be visible.
- **Separate public and private repos.** It would split the code from its context and
  double the maintenance. A gitignored private folder plus guardrails gives the same
  protection with one repo.
- **Relying on `.gitignore` alone.** It does not catch a secret pasted into a tracked file.

## Consequences
- Each contributor (or new clone) must run `pre-commit install` once.
- Docs and tests need fictional examples, which takes a little more care to write.
- Anything private that Claude Code needs goes in `CLAUDE.local.md`, not `CLAUDE.md`.

## Open questions
- None for now.

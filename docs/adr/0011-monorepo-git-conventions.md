# 0011. Monorepo and git conventions (commits, branches, merges)

- **Status:** Proposed
- **Version:** 1.1
- **Date:** 2026-12-12

## Context
A single developer builds both the frontend and the backend, and most features change
the API contract on both sides at once. The git history is part of the portfolio:
reviewers should be able to read it, and CI/CD (look for *CI/CD*) needs a predictable structure
to decide what to test and deploy.

## Decision

**One repository (monorepo)**, laid out as:
```
backend/    API service, own Dockerfile
frontend/   web app, own Dockerfile
infra/      Terraform (look for *Infrastructure*)
docs/adr/   decisions
```
Each side builds its own image and deploys on its own, even though they share a repo.

**Commits follow Conventional Commits:** `type(scope): summary`
- Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `ci`, `build`, `perf`.
- Scopes: `backend`, `frontend`, `infra`, `docs`, `ci`, or a finer area when clearer
  (`rag`, `auth`, `telemetry`, `db`).
- Summary: imperative, lowercase, no trailing period, ≤ 72 chars.
- Breaking change: `!` after the scope (`feat(backend)!: ...`) and a `BREAKING CHANGE:` footer.
- Examples: `feat(rag): add RRF fusion of vector and full-text results`,
  `fix(frontend): render citation links`, `docs(adr): add git conventions decision`.

**Branches are short-lived and named `type/short-description`** (kebab-case), using the
same types as commits, e.g. `feat/hybrid-retrieval`, `fix/citation-links`, `docs/git-conventions`.
They live a day or two at most.

**Merging:**
- Every change reaches `main` through a pull request, even when working alone.
- PRs are **squash-merged** (the only merge method enabled). The PR title must follow the
  commit format, so it becomes the single commit on `main`. Branches are deleted after merge.
- `main` is protected by a repository rule: no direct pushes, no force-pushes, no deletion,
  and CI must pass before merging (required once CI exists, look for *CI/CD*).
- `main` is always deployable.

**Enforcement:** a commit-msg hook (run by the `pre-commit` tool, which already runs the secret
scan) checks the format locally, and CI checks the PR title.

## Alternatives considered
- **Separate frontend and backend repos.** That suits separate teams. Here it would
  split atomic changes across two PRs and duplicate CI and docs.
- **Git Flow (`develop`, `release/*`, `hotfix/*`).** It is built for scheduled releases,
  which is too heavy for continuous deployment by one developer.
- **Free-form commit messages.** The history would be harder to read, and changelogs could not be generated.

## Consequences
- The history on `main` reads as one clean line per change.
- CI can use path filters to run only what changed (look for *CI/CD*).
- Version tags and a changelog can later be generated from commits (e.g. release-please).
- Even small changes need a branch + PR, which adds a little overhead.

## Open questions
- Whether to adopt release-please for version tags now or later.

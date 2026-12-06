---
description: Refresh repo documentation (AI_CONTEXT / TODO / TECHDEBT / docs) based on code changes since the docs were last updated. Classifies the drift and proposes patches. Does not commit.
argument-hint: "[base-ref]"
---

# /update-docs

Refresh repo documentation after meaningful code changes. Runs **on demand**,
not on every commit. It works out what changed since the docs were last
touched, classifies the drift, and proposes doc updates. **Does not commit** —
the developer reviews the proposed patches first.

## Determine the baseline

The baseline is the state of the repo when the docs were last synced.

1. If `$ARGUMENTS` is given, use it verbatim as the base ref (a SHA or branch).
2. Otherwise, derive it from the canonical doc's last change:

   ```bash
   git log -1 --format=%H -- docs/AI_CONTEXT.md
   ```

   Fallback to the last commit touching any doc if that returns nothing:

   ```bash
   git log -1 --format=%H -- docs/ README.md CLAUDE.md
   ```

State the resolved baseline (`<sha> — "<subject>"`) before proceeding.

## Collect the drift

```bash
git diff <baseline>..HEAD --stat -- apps/ packages/ env/ docker-compose*.yml
git diff <baseline>..HEAD --name-only -- apps/ packages/ env/ docker-compose*.yml
```

(Exclude `docs/**` itself from the drift.) Pull file-level diffs only for files
likely to affect documentation (new routes/endpoints, serializers, models,
settings/env, integrations, shared primitives). If there is no drift, say so in
one line and stop.

## Classify each change

- `architecture` — rendering boundary, data flow, caching, a new subsystem.
- `feature` — a user-facing flow worth reflecting in state/docs.
- `infra` — CI/CD, Docker, deploy, env vars.
- `integration` — a new external service or a contract change.
- `convention` — a repo-wide rule (commits, lint, branch, scripts).
- `techdebt` — a deliberate compromise / "not done properly yet".
- `minor` — no doc update needed.

## Decide targets

- `architecture` / `feature` / status changes → `docs/AI_CONTEXT.md`
  (current state) and, when a feature shipped or scope moved, `docs/TODO.md`.
- `techdebt` → `docs/TECHDEBT.md` (with reason + priority — project rule).
- `convention` → `docs/architecture/CONVENTIONS.md`, and `CLAUDE.md` /
  `apps/*/CLAUDE.md` only if a rule the agent must follow changed.
- Product behaviour / domain → the matching file under `docs/product/**`.
- `infra` / env → `docs/infrastructure/**` (e.g. `DEPLOY_DOCKER.md`, `VPS.md`).
- Reuse an existing file if the topic already has one; don't create a duplicate
  or leave an empty stub.

## Output

- A classification table (file → category → target doc).
- Proposed patches for each touched doc, shown in chat.
- **No writes until confirmed.** After confirmation, apply the edits; commit
  separately via `/commit`.

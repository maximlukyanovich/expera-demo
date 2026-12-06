---
description: Stage and commit current changes following project conventions (lint/typecheck/tests, gitmoji + Conventional Commits, no Co-Authored-By, separate commits per task).
argument-hint: "[scope or short hint]"
---

# Commit current changes

Goal: produce a clean commit (or several) for the working-tree changes, following all project conventions defined in `CLAUDE.md`, `apps/web/CLAUDE.md`, `apps/api/CLAUDE.md` and the rules accumulated in memory.

Invoking `/commit` itself counts as the user's authorization — proceed straight through to `git commit` once the checks pass and the message is drafted. Do not pause to ask "shall I commit?". Never amend an existing commit. Never push.

## Hard rules (do not violate)

- **Do not edit source files yourself** (no `Edit`/`Write`/`NotebookEdit`). It's fine to run project tooling that rewrites files as part of normal workflow — `pnpm web:lint:fix`, `pnpm types:generate`, etc. — and to include the resulting changes in the commit.
- **Never** add `Co-Authored-By: …`.
- **Never** amend an existing commit.
- **Never** push.
- **Never** use `--no-verify` to bypass hooks.
- **Never** stage `.env`, `*.local.*`, credentials, generated build dirs, or anything sensitive.
- **Do not** ask the user "shall I commit?" — `/commit` already authorizes the commit. Only stop and ask if a check fails, the diff is ambiguous to split into groups, or you spot something risky (potential secret, unrelated changes mixed in, etc.).

## 1. Survey the working tree

Run these in parallel:

```bash
git status
git diff
git log --oneline -10
```

If the working tree is clean, stop with a friendly message — there's nothing to commit.

## 2. Run pre-commit checks

Pick the relevant checks based on which areas changed (look at the paths in `git status`):

- If anything under `apps/web/` changed:
  - `pnpm web:lint` first — read-only check. If it reports errors, run `pnpm web:lint:fix` once, then `pnpm web:lint` again. If anything still fails after autofix, stop and report errors to the user (do not hand-edit).
  - `pnpm web:typecheck` — must pass. If it fails, stop and report (do not hand-edit fixes).
- If anything under `apps/api/` changed:
  - `pnpm api:pytest` for the affected app(s) if there are relevant tests. Don't run the whole suite if changes are localized — be selective.
- If the API contract appears to have changed (serializers, models exposed via DRF, OpenAPI annotations) but `packages/types/src/schema.d.ts` is **not** in the diff: run `pnpm types:generate` and include the regenerated `apps/api/openapi/schema.json` and `packages/types/src/schema.d.ts` in the commit.

If any check fails — stop, surface the error verbatim, and let the user fix it manually before re-running `/commit`. Do **not** auto-skip with `--no-verify`.

## 3. Plan the commits

Project rule: **one task = one commit**. If `git status` shows changes that obviously belong to several different tasks (e.g. agreement fixes + unrelated docs + a typo in another module), propose a split:

- Group 1: <description> — files X, Y
- Group 2: <description> — files Z

and stage/commit them separately. Confirm the grouping with the user if it isn't trivial.

If everything belongs to one task, proceed as a single commit.

## 4. Draft commit message(s)

Follow the **`commit-conventions`** skill (`.claude/skills/commit-conventions/`)
for the exact format — it is the single source of truth and the `commit-msg`
hook enforces it. In short:

- Subject: `:gitmoji: type(scope): Subject` — gitmoji in `:shortcode:` form
  (`:sparkles:` feat, `:bug:` fix, `:memo:` docs, `:recycle:` refactor, …),
  English, imperative, ≤ 72 chars, no trailing period.
- Body: explain *why* and *what changed semantically*, one item per line
  `- `; group by area (Backend / Frontend / Admin / Migrations / Docs / Tests)
  when relevant.
- **No `Co-Authored-By` / attribution.** No issue IDs unless asked.

Pass the body via HEREDOC to preserve newlines:

```bash
git commit -m "$(cat <<'EOF'
:sparkles: feat(area): Short summary

- Why this change and what it does semantically.
- Second bullet.
EOF
)"
```

## 5. Show the plan, then commit

Before running `git commit`, print **for visibility** (not for confirmation):

- The resolved file groups (which files go into which commit, if multiple).
- The drafted commit message(s) verbatim.
- A brief one-line summary of *what* the commit does.

Then proceed straight to step 6. The `/commit` invocation is the user's authorization — do not pause for a "yes". Only stop and ask if a pre-commit check failed, the grouping is genuinely ambiguous, or you spot something risky to include (potential secret, unrelated changes mixed in, etc.).

## 6. Execute the commit(s)

Stage only the files belonging to the current group (use explicit paths, not `git add -A` — avoids accidentally including secrets, build artifacts, or unrelated changes):

```bash
git add path/one path/two path/three
git commit -m "$(cat <<'EOF'
…
EOF
)"
```

Then run `git status` to verify the working tree state. If there are more groups, repeat from step 6 for the next group.

## 7. Wrap up

Print:
- `git log --oneline -<N>` showing the newly created commit(s) at the top.
- A short note that nothing was pushed (project rule). The user pushes themselves when ready.

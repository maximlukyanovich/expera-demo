---
description: Generate PR title and description (in English) for the current branch against develop/staging/main, printed directly to chat.
argument-hint: "[target-branch]"
---

# Generate PR title and description

Goal: produce a PR title and description for an upcoming Pull Request from the current branch into a target branch. **Print the texts directly into the chat — do not write any files.** The user copies them into GitHub themselves.

## Determine target branch

1. Get the current branch:
   ```bash
   git branch --show-current
   ```
2. If the user passed an argument (`$ARGUMENTS`), use it as the target branch verbatim.
3. Otherwise, pick the default by the **current** branch:
   - on `develop` → target is `staging`
   - on `staging` → target is `main`
   - on any other branch (e.g. `feature/*`, `fix/*`) → target is `develop`
4. State the resolved current → target pair to the user before proceeding.

## Collect the diff

```bash
git fetch origin <target> --quiet 2>/dev/null || true
git log --no-merges --reverse <target>..HEAD --pretty=format:'%h %s%n%b%n---'
git diff --stat <target>...HEAD
git diff <target>...HEAD
```

(Fall back to `origin/<target>` if the local branch is missing. Do not push or fetch anything destructive.)

If there are no commits between branches, stop with a clear message — there is nothing to PR.

## Output

Print everything **into the chat** — no files. Use this layout:

1. One line with the resolved pair: `current-branch → target-branch`.

2. **Title block** — a fenced plain block (so the user can copy as-is). The string inside is plain text:
   - no markdown / no leading hashes / no trailing punctuation,
   - ≤ 70 characters when possible,
   - plain Conventional-Commit style when the change cleanly fits one (`feat(area): …`, `fix(area): …`, `refactor(area): …`), otherwise a short imperative summary — **no gitmoji in PR titles** (commits carry gitmoji, PR titles stay plain for the GitHub UI),
   - single line.

3. **Description block** — a single fenced markdown block, ready to paste into GitHub's PR body. Follow this structure (omit any section that doesn't apply, no need for placeholders):

   ```markdown
   ## Summary

   1–3 bullets on why and the user-visible outcome. No file paths here.

   ## Changes

   Group bullets by area where it helps clarity (**Backend**, **Frontend**, **Admin**, **Migrations**, **Docs/Tests**). Each bullet is a concrete behavioural change, not a list of touched files. Reference key files inline only when it adds value, e.g. `apps/api/agreements/pdf.py`.

   ## Migrations / Deploy notes

   Only if the diff contains new migrations, schema changes, env vars, infra config, or anything that requires action on deploy. Otherwise omit this section entirely.

   ## Test plan

   Checklist of what was verified or what reviewers should verify, as **checkboxes** (`- [ ]`), not plain bullets. Mention `pnpm web:lint` / `pnpm web:typecheck` / `pnpm api:pytest` if those were run, plus relevant manual checks (admin flows, PDF rendering, partner pages, UI verification via Playwright, etc.). Example:

   ```markdown
   - [ ] `pnpm web:lint` / `pnpm web:typecheck` pass
   - [ ] `pnpm api:pytest` for affected apps pass
   - [ ] Certificate page verified in the browser (light/dark, narrow/wide)
   ```

   ## Risks / follow-ups

   Optional — only if the change has known risks, feature flags, deferred items, or a `docs/TECHDEBT.md` entry. Otherwise omit.
   ```

Tone:
- English, neutral, technical.
- Past tense / present perfect for "what changed", imperative for the PR-title.
- Skip filler ("This PR adds…", "In this commit…").
- Don't reproduce the diff line-by-line — write what changed semantically.

## Hard rules

- Never write files. Output is chat-only.
- Never run `gh pr create` or push.
- Never include `Co-Authored-By: …`.

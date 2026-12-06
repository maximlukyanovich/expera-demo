---
description: Walk the deploy chain (feature/* → develop → staging → main) up to a target branch, pushing and merging via PRs with confirmation at each boundary.
argument-hint: "[develop|staging|main]"
---

# Promote work along the branch chain

Goal: advance the current work along the deploy chain
`feature/* → develop → staging → main` up to a chosen target branch. For each
segment that still has un-promoted commits, push (where allowed), open a PR
following the `/prepare-pr` rules, wait for CI to go green, confirm with the
user, merge via `gh pr merge`, then pull the just-merged target locally before
moving to the next segment. Skip any segment whose source is already up to
date with its target.

## Hard rules (do not violate)

- **Never** `git push` directly to `staging` or `main` (or to any branch
  "above" `develop`). Their advancement happens only through `gh pr merge`.
  This is a project-level invariant — it stays true even if a segment looks
  trivially fast-forwardable.
- **Always confirm** with the user before each `git push` and before each
  `gh pr merge`. A single confirmation at the start of a `/promote` run is
  not blanket authorisation — re-confirm at each boundary.
- **Never** use `git push --force`, `gh pr merge --admin`, `--no-verify`,
  `--no-gpg-sign`, or any other flag that bypasses CI / branch protection.
- **Do not commit** as part of `/promote`. Commits are produced by `/commit`
  before this command runs. If the working tree is dirty, stop and ask the
  user to run `/commit` first.
- **Never** include `Co-Authored-By: …` in PR bodies (handled inside the
  `/prepare-pr` rules already).
- **Never** push or merge anything the user did not explicitly authorise via
  the chosen `<target>` argument. If the chain reaches `main`, the run ends
  there even if there are further hypothetical destinations.

## 1. Determine target

1. Get the current branch:
   ```bash
   git branch --show-current
   ```
2. Resolve the target:
   - If the user passed an argument (`$1`), use it verbatim. It MUST be one of
     `develop`, `staging`, `main`. Otherwise stop with a clear error.
   - Otherwise, pick the default by the **current** branch:
     - on `develop` → target `staging`
     - on `staging` → target `main`
     - on any other branch (including `feature/*`, `fix/*`) → target `develop`
3. Print the resolved pair: `current → target`.

## 2. Validate the working tree

```bash
git status --porcelain
git stash list
```

- If there are uncommitted changes (modified, staged, or untracked files that
  belong to the project), stop and tell the user to run `/commit` first.
  Do not attempt to commit on their behalf.
- A non-empty stash list is fine — just mention it once so the user knows.

## 3. Build the chain segments to walk

The full chain is:

```
current-branch → develop → staging → main
```

Take the prefix of this chain that ends at `<target>`. For example:

- current = `feature/foo`, target = `develop` → segments: `[feature/foo → develop]`
- current = `feature/foo`, target = `staging` → segments: `[feature/foo → develop, develop → staging]`
- current = `develop`, target = `main` → segments: `[develop → staging, staging → main]`
- current = `staging`, target = `main` → segments: `[staging → main]`

If the current branch is **already** at or beyond the target on the chain
(e.g., current = `develop`, target = `develop`), there's nothing to do — stop
with a friendly message.

## 4. Walk each segment

For every segment `<source> → <segment-target>`, in order:

### 4a. Refresh remotes

```bash
git fetch origin <source> --quiet 2>/dev/null || true
git fetch origin <segment-target> --quiet 2>/dev/null || true
```

If the source isn't `develop` and isn't a `feature/*`/`fix/*`-style branch
(i.e. it's `staging`), skip the source fetch — staging only advances via
merges. Use `origin/<source>` as the comparison ref.

### 4b. Detect whether the segment has anything to promote

Compare the source against `origin/<segment-target>`:

```bash
git log --no-merges origin/<segment-target>..<source-ref> --pretty=format:'%h %s' | head
```

- For the first segment, `<source-ref>` is the local current branch (its
  unpushed local commits should be included).
- For later segments, `<source-ref>` is `origin/<source>` because by then the
  source has been merged remotely (we pulled it locally too).

If the diff is empty, **skip this segment** with a one-line note ("X is
already at Y, nothing to promote") and continue to the next segment. **Do
not stop the run** — the user may want to advance the remaining chain even
when a middle segment is already synced (e.g. `develop ≡ staging` but
`staging ≠ main`).

### 4c. Push the source (only when allowed)

Only the **first** segment may need a `git push`, and only when the source
is `develop` or a feature/fix-style branch:

- If the source is `develop` or a `feature/*` / `fix/*` branch, AND its local
  ref is ahead of `origin/<source>` — pause, print the commits that will be
  pushed, and ask the user to confirm. On confirmation, run:
  ```bash
  git push -u origin <source>
  ```
- If the source is `staging` — **never push**. If the local `staging` is
  somehow ahead of `origin/staging`, stop with an error: this should never
  happen and indicates the user has been hand-modifying `staging` locally.
- If the source is `main` — also never push. Same error.

### 4d. Generate the PR text

Use the same rules as `/prepare-pr` to produce title and body:

- English, neutral, technical.
- Title: plain Conventional Commits style when the change cleanly fits one
  (`feat(area): …`, `fix(area): …`, `refactor(area): …`); otherwise a short
  imperative summary. Plain text, **no gitmoji** (commits carry gitmoji, PR
  titles stay plain), ≤ 70 chars when possible, no markdown, no trailing
  period, single line.
- Body sections (omit ones that don't apply, no placeholders):
  `## Summary`, `## Changes` (grouped by area: Backend / Frontend / Admin /
  Migrations / Docs / Tests), `## Migrations / Deploy notes` (only if the
  diff has new migrations, schema changes, env vars, infra config),
  `## Test plan` (as **checkboxes** `- [ ]`, not plain bullets; mention
  `pnpm web:lint` / `pnpm web:typecheck` / `pnpm api:pytest` when those were
  run, plus relevant manual checks),
  `## Risks / follow-ups` (only if there are real risks).
- Past tense / present perfect for "what changed", imperative for the title.
- Skip filler ("This PR adds…", "In this commit…").
- Don't reproduce the diff line-by-line.
- **Never** include `Co-Authored-By: …`.

Print the resolved pair, the title, and the body in the chat **before**
opening the PR, so the user can see what is about to land. Then continue.

### 4e. Open or update the PR

Check if a PR already exists from `<source>` to `<segment-target>`:

```bash
gh pr list --head <source> --base <segment-target> --json number,url,state,title --limit 5
```

- No PR yet → create one:
  ```bash
  gh pr create --base <segment-target> --head <source> \
      --title "<title>" --body "$(cat <<'EOF'
  <body>
  EOF
  )"
  ```
- An open PR already exists → reuse it. If new commits were pushed in 4c,
  the PR will pick them up automatically. Optionally update the title/body
  if they have drifted from the regenerated text — only with user
  confirmation, since it overwrites prior text.
- A closed-but-not-merged PR exists → re-open or open a fresh one; ask the
  user which they want.

Print the PR URL.

### 4f. Wait for CI to go green

```bash
gh pr checks <PR-number>
```

- If checks are pending: tell the user, then offer to either (a) keep
  polling with `gh pr checks --watch` (foreground), or (b) schedule a
  follow-up via `/schedule` so the conversation is freed up. Pick whichever
  the user wants — don't burn the prompt cache with naive sleep loops.
- If checks fail: stop, print the failing job(s) and a hint to inspect with
  `gh run view --log-failed` or `gh pr checks <PR> --watch`. Do not
  auto-retry. Do not bypass.
- If there are no checks configured at all on this segment, that's fine —
  proceed to merge after user confirmation.

### 4g. Merge the PR

When CI is green (or absent):

- For `<segment-target>` ∈ {`staging`, `main`} — explicitly remind the user
  that merge will trigger an auto-deploy (staging → staging environment,
  main → production). Pause and re-confirm even if `/promote` was started
  with the higher target as argument.
- For `<segment-target>` = `develop` — still confirm, but it's lower-blast.

Use the project's preferred merge strategy. If unknown, default to a regular
merge commit; do not squash unless the user has explicitly said so for this
project.

```bash
gh pr merge <PR-number> --merge
```

Verify the PR is actually merged afterwards before moving to the next
segment:

```bash
gh pr view <PR-number> --json mergedAt,state
```

If `mergedAt` is null / state is not `MERGED`, stop and surface the error.

### 4h. Refresh the merged target locally

Before running the next segment, pull the just-merged target so the next
diff comparison reflects reality:

```bash
git fetch origin <segment-target> --quiet
git checkout <segment-target>
git pull --ff-only origin <segment-target>
```

If the fast-forward fails (local `<segment-target>` has unrelated commits),
stop with a clear message — that's a desync that needs human attention.

## 5. Wrap up

After the last segment is merged (or skipped), print:

- A short summary: which segments were merged, which were skipped (empty
  diff), and the URLs of the PRs that were opened/merged.
- The resulting `git log --oneline -5` of the local `<target>` branch.
- A reminder that nothing was force-pushed and no branch protection was
  bypassed.
- If the user is now on `<target>` locally, that's fine. If they were
  originally on a `feature/*` branch, switch back to it explicitly:
  ```bash
  git checkout <original-branch>
  ```
  so they can continue working there.

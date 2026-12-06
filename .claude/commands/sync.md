---
description: Merge a target branch (default develop) into the current branch and surface only the shared primitives the target just shipped that may replace a local re-implementation on our branch.
argument-hint: "[target-branch]"
---

# /sync

Merge the target branch (default `develop`) into the current feature branch and
surface **only** the cases where the target just shipped a shared primitive
that may replace a local re-implementation on our branch. Token-efficient by
design — this is not a full inventory.

## Inputs

- `$ARGUMENTS` — target branch to sync from. Defaults to `develop`.

## Steps

1. **Pre-flight.**
   - Refuse if `git status --porcelain` is non-empty: ask the developer to
     `/commit` or stash first; do not stash for them.
   - Refuse if the current branch **is** the target (or is `main`/`staging`).
   - Otherwise: `git fetch origin <target>`.

2. **Merge.**

   ```bash
   git merge origin/<target> --no-edit
   ```

   Merge (not squash/rebase) — consistent with `/promote`, preserves history.
   On conflicts: stop and let the developer resolve; do not auto-resolve.
   On "Already up to date": say so in one line and exit — no report. On a clean
   merge, run the relevant checks (`pnpm web:typecheck` if web changed) and
   surface failures.

3. **Capture the merge boundary.**

   ```bash
   OUR_TIP=$(git rev-parse HEAD^1)        # branch tip before merge
   TGT_TIP=$(git rev-parse HEAD^2)        # target tip
   BASE=$(git merge-base "$OUR_TIP" "$TGT_TIP")
   ```

4. **List what the target brought to the shared surface.**

   ```bash
   git diff --name-only --diff-filter=AM "$BASE".."$TGT_TIP" -- \
     apps/web/src/components/ui/ apps/web/src/lib/ packages/types/ \
     apps/web/src/components/*.tsx apps/api/
   ```

   Filter mentally to new primitives / shared helpers / material token or type
   changes. Skip pure className polish or class-order churn.

5. **List our branch's local additions/changes.**

   ```bash
   git diff --name-only "$BASE".."$OUR_TIP" -- apps/web/src/ apps/api/
   ```

   These are candidates for replacement — feature components that may have
   grown an ad-hoc primitive the target now provides centrally.

6. **Cross-check (the only step worth tokens).** For each entry from step 4,
   look for matches in step 5 using cheap heuristics first — do **not** open
   files speculatively.
   - **Name match** — target adds `Foo` → grep our diff for `Foo`-shaped JSX,
     classes, imports.
   - **Markup pattern** — target adds e.g. a card shell → grep our diff for the
     same wrapper pattern (`rounded-[var(--radius-lg)] bg-card p-…`).
   - **Token match** — target adds a design token / changes `globals.css` →
     grep our diff for the raw hex/px it now replaces.
   - **Hook / util / type match** — target adds a `lib/` helper or a
     `packages/types` field → grep our diff for inline logic doing the same.

   Read a candidate file fully **only when a heuristic hit lands**.

7. **Report only actionable deltas.** Per finding:

   ```
   target now provides: <primitive / token / hook / type>
   our branch has:      <file:line> doing the same thing
   suggested swap:      <one-line proposal>
   blast radius:        <local | crosses N files | unclear>
   ```

   Cap at ~8 findings. If more: list extras as one-liners. If none: say so in
   one line and stop.

## Hard rules

- **Don't auto-swap shared primitives.** `components/ui/`, `lib/`,
  `packages/types` are escalate-only — propose, never edit as part of `/sync`.
- **Don't dive into usage graphs** for the target's new primitive — the caller
  decides scope.
- **Don't produce a full inventory** of the shared surface.
- **Skip when there's no real merge** ("Already up to date").

## Token discipline

- [ ] Step 4/5 outputs read once, filtered mentally. No file reads yet.
- [ ] Step 6 runs greps, not full file reads.
- [ ] Files opened only on a heuristic hit.
- [ ] Final report ≤ 8 findings, each ≤ 4 lines.

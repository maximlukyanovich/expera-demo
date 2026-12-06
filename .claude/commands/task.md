---
description: Kickoff work on a task — pass the brief inline, optionally set up a branch, then return a plan (UI, API, or both). Loads the project skills and rules. No production code until confirmed.
argument-hint: "[ui|api] <task description>"
---

# /task

Single entry point for starting a piece of work. Takes the task brief **inline
as the command argument**, resolves the branch state, then produces a kickoff
plan grounded in the project rules and the existing code — UI, API, or both.

The command **only plans**. It does not write production code, does not commit,
does not call `gh`. After the plan is approved, work proceeds normally;
`/commit` and `/promote` close the loop.

This command is deliberately thin: the actual rules live in the project's
auto-loading skills and `CLAUDE.md` files. Load and apply them rather than
restating them here.

## Inputs

`$ARGUMENTS` carries an optional leading scope flavour followed by the **task
description** (the custom prompt):

1. **Leading `ui` / `api`** (optional) — narrow scope to a single facet.
   Default is **comprehensive** (both the UI and the API tracks).
2. **The rest of `$ARGUMENTS`** — the free-text task brief: what to build,
   acceptance criteria. When present it **is** the brief — don't ask again.
   (There is no Jira / issue tracker here; the brief is described inline.)

Forms:

- `/task add a category filter to the catalog` → comprehensive plan.
- `/task ui render the certificate page voucher card with a fixed price` → UI-only.
- `/task api add a partner-payout summary endpoint` → API-only.
- `/task` (no args) → ask for the brief.

## Hard rules

- Never `git checkout -b` / `git switch` without explicit developer
  confirmation. Never discard uncommitted work to switch — offer `/commit`
  (preferred) or `git stash` first.
- Never invent requirements. If the brief is ambiguous, **surface the open
  questions and agree before coding** rather than guessing.
- Cross-check the domain model and API contract against the real source of
  truth — the OpenAPI schema (`/api/schema/`, `packages/types`), serializers,
  and the catalog — rather than assuming a shape from prose.

## Steps

1. **Parse arguments.** Strip an optional leading `ui` / `api` flavour; the
   remainder is the inline task brief.
2. **Load the rules for the flavour.** Root `CLAUDE.md`, plus
   `apps/web/CLAUDE.md` (ui) / `apps/api/CLAUDE.md` (api), plus the skills that
   auto-load on this work: `reusable-components` (always),
   `testing-and-verification`, and `design-fidelity` (ui). Apply them; don't
   repeat them.
3. **Distil the brief.** Scope, acceptance criteria, the relevant slice of the
   API contract / data model. Never invent.
4. **Branch decision (optional).**
   - No branch requested → stay on the current branch; note it.
   - Branch requested, on `develop` → derive `feat/<slug>` (or `fix/<slug>`
     for a bug), show it, confirm, then `git checkout -b <target>`.
   - Branch requested, already on a feature branch → ask: fork a fresh branch
     here, stay and append, or abort. Never silent.
   - Working tree dirty before any switch → list the diff, offer `/commit` or
     `git stash`. Never discard.
5. **Reuse check (anti-duplication).** Before planning new code, search for
   existing implementations to reuse — primitives in `components/ui/`, shared
   components, `lib/` helpers, existing serializers/services. Plan to extend,
   not duplicate.
6. **Produce the plan** (one section per active flavour): files to
   create/modify, components/endpoints, data flow, build sequence. Call out:
   - which **tests** to write (pytest for api — both flag states where
     relevant; Playwright e2e / UI verification for web),
   - how the **UI will be verified** (Playwright MCP, states/responsive/theme),
   - where **context7** is needed to confirm a library API,
   - any **design reference** to follow exactly (or note none exists yet).
7. **Surface open questions and tolerated placeholders** explicitly instead of
   silently picking a side.

## Output

Markdown in chat:

- branch action taken (or "staying on <branch>"),
- the plan (one coherent document; for the comprehensive form the UI and API
  plans share the same brief preamble),
- an explicit list of open questions and tolerated placeholders.

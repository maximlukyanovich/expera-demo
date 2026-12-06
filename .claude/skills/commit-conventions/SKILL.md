---
name: commit-conventions
description: Repository commit message format — gitmoji (:shortcode:) + conventional type; use before proposing or composing any git commit message in this repo, or after the commit-msg hook rejects a message.
---

# commit-conventions

Rules for every commit in this repository. The subject format is enforced by
the `.githooks/commit-msg` hook (blocking) — a non-conforming message is
rejected at commit time.

## Subject format

```
:gitmoji: type(scope): Subject
```

- **Gitmoji** in `:shortcode:` form (e.g. `:sparkles:`, `:bug:`, `:memo:`).
  Unicode emoji characters (`✨`) are rejected by the hook.
- **Type** is a conventional-commits type: `feat`, `fix`, `refactor`, `docs`,
  `chore`, `test`, `style`, `perf`, `build`, `ci`, `revert`.
- **Scope** (optional) is a lower-case area of the repo: `certificates`,
  `payments`, `catalog`, `agreements`, `web`, `api`, `ui`, `i18n`, `infra`,
  `deploy`.
- **Subject** is imperative mood, capitalised, no trailing period, English.
- **No issue tracker / no Jira.** Do not put an issue code in the subject.
  Reference a GitHub issue at the end in parentheses only when one exists,
  e.g. `(#42)`. Omit otherwise.

### shortcode ↔ type (common)

| shortcode | type | meaning |
|---|---|---|
| `:sparkles:` | feat | new feature |
| `:bug:` | fix | bug fix |
| `:memo:` | docs | documentation |
| `:recycle:` | refactor | refactor |
| `:zap:` | perf | performance |
| `:white_check_mark:` | test | tests |
| `:wrench:` | chore | config / tooling |
| `:lipstick:` | style | UI / styling |
| `:globe_with_meridians:` | feat | i18n |
| `:lock:` | fix | security |
| `:fire:` | refactor | remove code |

### Examples

```
:sparkles: feat(certificates): Add single-use voucher activation
:bug: fix(web): Show used status for depleted voucher
:memo: docs(deploy): Document CERTIFICATE_VOUCHER_MODE
:recycle: refactor(web): Use "certificate" consistently in public copy
```

## Body format

- Blank line after the subject.
- **One item per line, prefixed with `- `.** Never cram multiple items into a
  single line separated by commas or semicolons.
- **When one bullet introduces several facets**, end its lead-in with `:` and
  nest the facets as indented `- ` sub-bullets.
- Group by area when helpful (**Backend** / **Frontend** / **Admin** /
  **Migrations** / **Docs** / **Tests**).
- Explain the **why**, not the what — the diff already shows the what.
- English.

## Forbidden in commits

- `Co-Authored-By` trailers.
- Any agent / tool attribution — `🤖 Generated with…`,
  `Co-Authored-By: Claude <…>`, "made with X" footers. The Claude Code
  default attribution is suppressed via `attribution: { commit: "", pr: "" }`
  in `.claude/settings.json`; do not add an equivalent by hand. The
  `commit-msg` hook also rejects these lines.
- Person names, links to chat / Slack / private notes not checked into the repo.
- Any language other than English.

## Before proposing a commit

1. Run the relevant checks for the changed areas: web → `pnpm web:lint`
   (+`pnpm web:lint:fix` on errors) then `pnpm web:typecheck`; api →
   `pnpm api:pytest` for the affected app(s). Do not propose a commit if they
   fail.
2. For UI changes, verify visually (dev server / Playwright MCP) — code
   compiling is not proof (see skill `testing-and-verification`).
3. One task = one commit. Split unrelated changes into separate commits.
4. Summarise the staged diff and **wait for explicit developer confirmation**
   before running `git commit` (project rule).
5. Use the HEREDOC form for multi-line messages so formatting survives shell
   quoting:

   ```sh
   git commit -m "$(cat <<'EOF'
   :sparkles: feat(scope): Subject

   - First bullet.
   - Second bullet.
   EOF
   )"
   ```

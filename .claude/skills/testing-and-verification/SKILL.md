---
name: testing-and-verification
description: How to prove a change actually works in this repo — write tests (pytest for the Django API, Playwright e2e for the web where valuable) and verify UI visually via the Playwright MCP. Use when implementing or reviewing any backend or frontend change.
---

# testing-and-verification

A change is not done when it compiles — it is done when it is proven to work.
This skill is the checklist for that proof. "Code compiles" and "lint passes"
are necessary, not sufficient.

## Backend (apps/api — Django/DRF, pytest)

- Add or update tests under `apps/api/tests/` for any behaviour change. Tests
  create data inline with `Model.objects.create(...)` (no factories) and flip
  settings via the pytest-django `settings` fixture
  (e.g. `settings.CERTIFICATE_VOUCHER_MODE = True`).
- **Cover both states of a feature flag.** When behaviour is gated behind a
  flag, test ON and OFF. Regression of the old path matters as much as the new
  one. The default flag state for the suite is pinned in `apps/api/tests/conftest.py`.
- Reuse existing fixtures/helpers in `conftest.py` and neighbouring test
  modules rather than re-seeding from scratch.
- Run selectively: `pnpm api:pytest` for the affected app(s) — don't run the
  whole suite for a localised change. Tests run in Docker
  (`docker compose run --rm --entrypoint pytest api`).
- API contract changed (serializers, DRF-exposed models, `@extend_schema`)?
  Regenerate types (`pnpm types:generate`) and assert the new field in a test.

## Frontend (apps/web — Next.js/React)

- Always run `pnpm web:lint` (+`pnpm web:lint:fix` on errors) and
  `pnpm web:typecheck` before considering a change ready.
- Add/extend Playwright e2e (the existing suite, seeded in Phase 0.T) for
  flows worth guarding end-to-end — purchase, activation, refund, voucher
  path. Don't write an e2e for trivial presentational tweaks.
- Pure UI/state logic worth isolating → a focused unit/component test; but
  prefer an e2e when the value is in the flow, not the unit.

## UI verification via Playwright MCP (required for visible UI changes)

For any change a user can see, verify it in a real browser with the Playwright
MCP tools — do not rely on reading the JSX:

- Navigate to the affected route(s) on the dev server, take a snapshot /
  screenshot, and confirm the change renders as intended.
- Check the **states**: empty, loading, error, populated; disabled/hover where
  relevant.
- Check **responsive** (narrow + wide) and **both themes** (light/dark) when
  the change touches layout, spacing, or colour.
- Exercise the interaction (click, fill, submit) rather than assuming it works.
- When a design/reference exists, compare against it element by element (see
  skill `design-fidelity`).

## Definition of done

- [ ] Relevant automated checks pass (`web:lint`, `web:typecheck`, `api:pytest`).
- [ ] New/changed behaviour has a test; feature flags tested ON and OFF.
- [ ] Visible UI verified in the browser (Playwright MCP), across states /
      responsive / theme as applicable.
- [ ] No placeholder data or `TODO`/`any` left behind unintentionally.

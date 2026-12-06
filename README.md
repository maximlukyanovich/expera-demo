# Expera

A marketplace of experience gift certificates for Georgia (prices in GEL). A buyer gifts a specific
partner service; the recipient activates the certificate, books a date with the partner, and the
partner confirms the booking and the provision of the service.

**Status: closed before launch (August 2026).** This repository is a snapshot of the code at the
time, published as a portfolio piece; it has no history and leaves out internal business documents.
A live demo with fictional data runs at **https://expera.mluk.dev** — the payment goes through a test
bank, no emails are sent, and a demo menu leads to the screens that are hard to reach otherwise.

Built by one developer from January to August 2026.

## What is inside

- **Buyer:** catalog with filters, service options (duration, number of people, variants), checkout
  with a scheduled delivery date, payment through a provider redirect, certificate PDF and invoice by email.
- **Recipient:** certificate page in ru / en / ka, activation that reveals the partner's contacts and an
  activation code, a one-time change of the gifted service, a review after the service is provided,
  refund request flow.
- **Partner:** a token-protected dashboard per activation (confirm / decline / reschedule a booking,
  mark the service as provided or a no-show), activation-code lookup, online signing of the partner
  agreement with a drawn signature and a generated PDF.
- **Operator:** Django admin for the catalog, partners, agreements, email templates and payouts.

## Stack

| Part | Technology |
|---|---|
| Web (`apps/web`) | Next.js 16 (App Router, Turbopack), React 19, TypeScript, Tailwind CSS v4, shadcn/ui, next-intl (ru/en/ka), TanStack Query, Framer Motion |
| API (`apps/api`) | Django 4.2, Django REST Framework, drf-spectacular (OpenAPI), Celery + Redis, PostgreSQL, WeasyPrint (PDF), Cloudinary (media) |
| Contract | OpenAPI schema → generated TypeScript types in `packages/types`, never written by hand |
| Payments | TBC and Bank of Georgia integrations behind one provider interface, plus a sandbox provider for tests and the demo |
| Delivery | Docker Compose behind Caddy on a VPS; the web ran on Vercel before the demo |

## Where to look

- `apps/api/certificates` — certificate lifecycle, activation, partner actions, PDF and email tasks.
- `apps/api/payments` — orders, provider integrations, webhooks, refunds, anti-fraud limits.
- `apps/api/agreements` — partner agreement templates, online signing, PDF rendering.
- `apps/api/demo` — the demo stand: scenario seeding through the real API views, nightly reset.
- `apps/web/src/components` — UI by feature; `apps/web/src/app/[locale]` — routes.
- `docs/` — architecture, conventions and flow guides (`docs/guides/flows/`).
- `CLAUDE.md`, `.claude/` — the rules and tooling used for AI-assisted development of the project.

The documentation is in Russian. Internal documents it mentions — `docs/business/`, `docs/TODO.md`,
`docs/PROJECT_CLOSURE.md`, the server notes — are not part of this snapshot.

## Tests

- 367 backend tests (pytest), run in Docker: `pnpm api:pytest`.
- Playwright end-to-end test of the purchase flow: `pnpm web:e2e`.

## Running locally

See [README of the API](apps/api/README.md) and [docs/infrastructure/DEMO.md](docs/infrastructure/DEMO.md).
In short: `docker compose up -d --build api celery_worker celery_beat`, then `pnpm install` and
`pnpm web:dev`.

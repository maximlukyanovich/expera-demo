# apps/web (Next.js)

Frontend приложения: витрина, покупка сертификата, активация, статус.

## Что здесь
- Next.js (App Router) + TypeScript
- Tailwind CSS
- Интеграция с API по контракту: OpenAPI — источник правды, типы не дублируем вручную

## Почему так
- Быстрый старт через официальную CLI: `create-next-app`
- Anti-drift: фронт типизируется от OpenAPI, а не «по памяти»

## Как запустить (локально)
Из корня монорепозитория:

```bash
pnpm -C apps/web dev
```

Или короткой командой из корня (см. `package.json`):

```bash
pnpm web:dev
```

Откройте http://localhost:3000

## Полезные ссылки (официальные)
- Next.js: https://nextjs.org/docs
- create-next-app: https://nextjs.org/docs/app/api-reference/cli/create-next-app
- Tailwind CSS: https://tailwindcss.com/docs

## Заметки
- Версия Node фиксируется в `.nvmrc` (в корне репо и в этой папке).
- Типы/SDK будем генерировать из OpenAPI в `packages/*` (см. `docs/architecture/WORKFLOW_PRINCIPLES.md`).

## Локальные настройки (SEO/env/i18n)

Принципы и точки настройки (Metadata API, canonical/alternates, JSON-LD, `NEXT_PUBLIC_SITE_URL`) описаны в:

- [docs/CONFIG.md](docs/CONFIG.md)

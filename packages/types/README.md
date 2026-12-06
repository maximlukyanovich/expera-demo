# packages/types

Пакет для TypeScript типов, полученных из OpenAPI спеки бэкенда (anti-drift).

## Что это
- Автогенерируемые типы из OpenAPI (`drf-spectacular` на бэке)
- Никаких ручных копий DTO/response-схем на фронте

## Почему так
- Контракт API — источник правды (см. `docs/architecture/WORKFLOW_PRINCIPLES.md`)
- Генерация типов предотвращает type drift между Django и Next.js

## Как сгенерировать
Из корня репозитория:

```bash
pnpm types:generate
```

Команда:
1) генерирует OpenAPI в `apps/api/openapi/schema.json`
2) генерирует типы в `packages/types/src/schema.d.ts`

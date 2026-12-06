# CLAUDE.md

Этот файл содержит инструкции для Claude Code (claude.ai/code) при работе с данным репозиторием.

## Проект

**Expera** — маркетплейс подарочных сертификатов на впечатления (Грузия, валюта GEL). Монорепозиторий: Next.js фронтенд + Django/DRF бэкенд.


### Фронтенд (apps/web)

```bash
pnpm web:dev          # dev-сервер → http://localhost:3000
pnpm web:build        # production-сборка
pnpm web:lint         # запуск ESLint
pnpm web:lint:fix     # автофикс ошибок линтера (запускать первым)
pnpm web:typecheck    # проверка типов TypeScript
```

### Бэкенд (apps/api)

```bash
docker compose up -d                 # запуск Postgres + Redis
docker compose up -d --build api     # запуск Django API в Docker
docker compose logs -f api           # просмотр логов API
pnpm api:migrate                     # применение миграций Django
pnpm api:createsuperuser             # создание admin-пользователя
pnpm api:seed:catalog                # наполнение каталога тестовыми данными
pnpm api:pytest                      # запуск тестов бэкенда
```

URL бэкенда:
- Healthcheck: http://127.0.0.1:8000/health/
- Swagger UI: http://127.0.0.1:8000/api/docs/
- Django admin: http://127.0.0.1:8000/admin/

### Генерация типов (anti-drift)

```bash
pnpm types:generate      # генерация OpenAPI-схемы + TS-типов в packages/types
```

**Только через Docker — другого пути нет намеренно.** Схему формируют версии `drf-spectacular` и `djangorestframework`, поэтому они точно запинены в `apps/api/requirements.txt`: при широких пинах пересборка образа молча меняла версию и вместе с ней контракт (вплоть до обязательности полей), а типы переставали быть воспроизводимыми. Генерация из окружения с другими версиями возвращает этот дрейф. Бампить версии — осознанно и сразу с `pnpm types:generate`.

### Git-хуки

```bash
pnpm hooks:install    # установка git-хуков из .githooks/
```


### Структура монорепозитория

```
apps/web        — Next.js 16 (App Router, Turbopack)
apps/api        — Django 4.2 + DRF
packages/types  — TypeScript-типы, автогенерированные из OpenAPI
docs/           — документация: продукт, архитектура, соглашения
```

### Фронтенд (apps/web)

Next.js 16, App Router, React 19, Tailwind CSS v4, shadcn/ui, `next-intl` (ru/en/ka), React Query, Framer Motion.

Подробные правила по React/Next.js/shadcn — в [apps/web/CLAUDE.md](apps/web/CLAUDE.md): клиентская навигация, декомпозиция компонентов, темизация, i18n, паттерны загрузки данных.

### Бэкенд (apps/api)

- Django-приложения: `catalog`, `certificates`, `payments`, `suggestions`, `gifts_api` (ядро)
- OpenAPI-схема на `/api/schema/` — единственный источник правды для контракта API
- Celery + Redis для асинхронных задач (доставка email, отложенные задания)
- Партнёрский флоу: `PartnerAccessToken` (hash+salt+pepper, TTL), `PartnerActivationEventLog`

### Деплой

- **Ветки**: `feat/*` (или `fix/ refactor/ chore/ docs/ perf/`) → PR в `develop` → PR в `staging` → PR в `main` (production)
- **Staging**: автодеплой при пуше в ветку `staging`
- **Production**: автодеплой при пуше в `main`
- Команда деплоя: `docker compose -f docker-compose.server.yml up -d --build`


### Язык
- Комментарии в коде: **русский**
- Идентификаторы в коде: **английский**
- Commit-сообщения: **английский**, формат **gitmoji + Conventional Commits**: `:shortcode: type(scope): Subject` (напр. `:sparkles: feat(web): …`). Детали — скил `commit-conventions`, enforcement — `.githooks/commit-msg`. См. [docs/architecture/CONVENTIONS.md](docs/architecture/CONVENTIONS.md)
- Вся документация (docs/*.md, README.md, CLAUDE.md): **русский**

### Anti-drift
OpenAPI — единственный источник правды. TypeScript-типы генерируются из него (`pnpm types:generate`). Никогда не дублировать типы вручную между бэкендом и фронтендом.

### Исправление ошибок линтера
Сначала запускать `pnpm web:lint` (проверка). Если есть ошибки — запускать `pnpm web:lint:fix` (автофикс). Исправлять вручную только если автофикс не помог.

### Перед коммитом
1. Если менялся фронтенд: запустить `pnpm web:lint`, при ошибках — `pnpm web:lint:fix`, затем `pnpm web:typecheck`
2. Если менялся бэкенд: при необходимости запустить `pnpm api:pytest`
3. Просьба пользователя «сделай коммит» (или вызов слэш-команды `/commit`) — это уже разрешение. Дополнительно подтверждать **не нужно**: показать черновик сообщения и сразу выполнить `git commit`. Останавливаться и спрашивать только если упала проверка, группировка изменений неоднозначна или замечено что-то рискованное (потенциальный секрет, посторонние изменения в дифе)

### Обновление документации
После завершения задачи обновлять `docs/AI_CONTEXT.md` и `docs/TODO.md`. Технические компромиссы фиксировать в `docs/TECHDEBT.md`.

**Вопросы, требующие юр-подтверждения, записывать сразу** в docs/business/LEGAL_QUESTIONS.md (потребительское право, клиентские тексты, партнёрский договор) — не откладывая «до разговора с юристами», иначе теряются. Вопросы по лицензированию/эквайрингу/MoR живут в docs/business/ACQUIRING_SUBMISSION_CHECKLIST.md, налоговые — в плане (FU3).

### Накопление правил и подводных камней

По мере работы важные правила, найденные подводные камни и неочевидные решения **записывать в подходящий CLAUDE.md** (этот файл — для общих правил, [apps/web/CLAUDE.md](apps/web/CLAUDE.md) — для фронта, [apps/api/CLAUDE.md](apps/api/CLAUDE.md) — для бэка), чтобы будущие сессии их учитывали и не повторяли ошибок.

### Запущенные сервисы и перезагрузка кода

`docker-compose.yml` для api использует `gunicorn --workers 3` **без `--reload`**, и Django при `DEBUG=False` кеширует загруженные шаблоны. Любые изменения в Python-коде или HTML-шаблонах **не подхватятся автоматически** — после правок нужен `docker compose restart api`. Volume `./apps/api:/app` пробрасывает файлы, но процесс gunicorn уже импортировал старые модули.

## Инструменты Claude Code (команды, скилы, хуки)

Инструкции разложены по слоям, чтобы не дублировать правила в промптах:

- **Команды** (`.claude/commands/`) — воркфлоу под явный вызов: `/task` (постановка задачи + план, грузит скилы), `/sync` (синк с веткой + поиск дублей), `/commit`, `/prepare-pr`, `/promote`, `/update-docs`.
- **Скилы** (`.claude/skills/`) — автозагружаемые правила для повседневной работы: `reusable-components` (переиспользование/анти-дубль), `commit-conventions` (gitmoji), `testing-and-verification` (тесты + Playwright MCP), `design-fidelity` (точное следование дизайну).
- **Хуки** — enforcement: `.githooks/commit-msg` (формат коммита, blocking), `.githooks/pre-commit` (eslint); Claude PostToolUse — `check_locale_parity` (i18n ru/en/ka), `check_metadata_title`; UserPromptSubmit — компактный свод рабочих правил.

## Важные документы

- [docs/AI_CONTEXT.md](docs/AI_CONTEXT.md) — текущее состояние проекта, что готово/что нет
- [docs/architecture/CONVENTIONS.md](docs/architecture/CONVENTIONS.md) — соглашения по коду и UI
- [docs/TECHDEBT.md](docs/TECHDEBT.md) — известный технический долг
- [docs/product/PRODUCT.md](docs/product/PRODUCT.md) — продуктовая спецификация

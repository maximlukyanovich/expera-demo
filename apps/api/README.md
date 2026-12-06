# apps/api (Django + DRF)

Backend приложения: бизнес-логика, API, админка.

## Что здесь будет
- Django project + DRF API
- Публикация OpenAPI (контракт)
- Django Admin для операций MVP
- Background-задачи (напоминания, PDF) — позже

## Почему так
- Django Admin ускоряет MVP (CRUD + модерация)
- DRF + OpenAPI позволяет держать контракт стабильным и генерировать типы для фронта (anti-drift)

## Как перенастроить
- **БД**: локально Postgres через docker-compose; при необходимости можно заменить на SQLite для быстрых прототипов (не для продакшена)
- **OpenAPI**: источник правды; при изменениях API обновляем спеку и (если настроено) регенерируем TS типы
- **Фоновые задачи**: сначала синхронно/cron, затем очередь (например, Celery/RQ) — решение фиксируем в `docs/TECHDEBT.md`

## Локальный запуск

Подробная инструкция (запуск/остановка) лежит тут: `apps/api/docs/RUN.md`.

Коротко:

### Вариант A (рекомендуется): API в Docker Compose

```bash
cp env/api.example.env .env
docker compose up -d --build api
```

Остановить:

```bash
docker compose stop api
```

Проверить статус контейнеров:

```bash
docker compose ps
```

Логи:

```bash
docker compose logs -f api
```

Создать admin-пользователя (Django Admin):

```bash
pnpm api:createsuperuser
```

Засидировать тестовые данные каталога:

```bash
pnpm api:seed:catalog
```

> Запуск Django на хосте через `.venv` больше не поддерживается — toolchain намеренно Docker-only (см. корневой [CLAUDE.md](../../CLAUDE.md)). API, миграции, тесты и генерация типов выполняются только через `docker compose`.

Полезные URL:
- Healthcheck: http://127.0.0.1:8000/health/
- Swagger UI: http://127.0.0.1:8000/api/docs/
- OpenAPI schema: http://127.0.0.1:8000/api/schema/
- Django admin: http://127.0.0.1:8000/admin/

Генерация TS типов из OpenAPI (anti-drift):

```bash
pnpm types:generate
```

Остановка:
- Docker: `docker compose stop api` (или `docker compose down` для всего)
- Runserver на хосте: `Ctrl+C` в терминале

### SQLite fallback (быстрый прототип)
Можно переключиться на SQLite, выставив:

```bash
DJANGO_DB_ENGINE=sqlite
```

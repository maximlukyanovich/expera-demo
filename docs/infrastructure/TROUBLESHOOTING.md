# Troubleshooting и известные ловушки VPS

Набор типичных проблем и способов их диагностики на VPS `expera-vps`. Пополняем по мере инцидентов.

## 1. «Из какой директории я сейчас оперирую стеком?»

На сервере две директории с одинаковым именем `repo`:
- `/srv/expera/production/app/repo`
- `/srv/expera/staging/app/repo`

Если выполнить `docker compose ...` не оттуда, откуда нужно, можно случайно посмотреть логи другого окружения, решить что «сервисов нет», или (хуже) переключить не тот стек.

**Правила:**
- Всегда `cd` в нужную директорию перед командами.
- Имена контейнеров разделены через `COMPOSE_PROJECT_NAME`: `production-api-1` vs `staging-api-1`. Это хороший индикатор, какой compose реально поднят.

**Быстрая проверка, какой стек активен:**
```bash
docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'
```

## 2. Диагностика «что реально запускает контейнер»

В минимальном образе Django **нет `ps`, `curl`, `bash`** — привычные `ps aux` не работают.

Что работает:

```bash
# из хоста — какая команда/entrypoint у контейнера
docker inspect production-api-1 --format '{{.Config.Cmd}} {{.Config.Entrypoint}}'

# изнутри — cmdline PID 1
docker compose -f docker-compose.server.yml exec api sh -lc 'cat /proc/1/cmdline | tr "\0" " "; echo'

# логи
docker compose -f docker-compose.server.yml logs --tail=200 api
docker compose -f docker-compose.server.yml logs -f api
```

## 3. Админка отдаёт 500 при `DJANGO_DEBUG=0`

Исторический инцидент. Проверять по убыванию вероятности:

1. **Запущен ли Gunicorn, а не `runserver`?**
   ```bash
   docker compose -f docker-compose.server.yml exec api sh -lc 'cat /proc/1/cmdline | tr "\0" " "; echo'
   ```
   Должно быть `gunicorn gifts_api.wsgi:application ...`. Если `python manage.py runserver` — это баг в [Dockerfile.prod](../apps/api/Dockerfile.prod) или compose-override.

2. **Собрана ли статика?**
   В логах warning `No directory at: /app/staticfiles/` → `collectstatic` не выполнился.
   В нашем `docker-compose.server.yml` это автоматизировано через `DJANGO_COLLECTSTATIC=1`. Если выключено — руками:
   ```bash
   docker compose -f docker-compose.server.yml exec api python manage.py collectstatic --noinput
   ```

3. **`ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS`** — см. [env/api.example.env](../../env/api.example.env) и [DEPLOY_DOCKER.md §8](DEPLOY_DOCKER.md).

4. **HTTPS detection за Cloudflare** — Nginx должен слать `X-Forwarded-Proto $scheme`, в Django — `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`.

## 4. 413 Request Entity Too Large в админке

Nginx по умолчанию режет тело запроса до ~1 MB, а админка Django грузит медиа. В server-блоке Nginx нужно:

```nginx
client_max_body_size 50m;
```

## 5. Cloudflare Universal SSL и 2-уровневые поддомены

Wildcard `*.expera.ge` **не покрывает** `api.staging.expera.ge` (два уровня). Поэтому:
- staging API — `api-staging.expera.ge` (один уровень)
- не создавать новые поддомены вида `<service>.<env>.expera.ge` без отдельного сертификата

Сейчас для `api.expera.ge` и `api-staging.expera.ge` используется **Cloudflare Origin Certificate** (Full/Strict). Режим Flexible не используется.

## 6. Смена `POSTGRES_PASSWORD` после первого старта

Postgres инициализирует роль из env **только при создании volume**. Изменение `POSTGRES_PASSWORD` в `.env` на работающем volume **не сменит пароль**. Варианты:
- сменить пароль роли вручную (`ALTER USER gifts WITH PASSWORD '...'`) и синхронизировать `.env`
- пересоздать volume (потеря данных — сначала дамп)

## 7. Nginx: `conflicting server name ... ignored`

Два блока `server {}` с одинаковыми `server_name` + `listen`. Nginx применит один, второй проигнорирует. Решение — оставить один блок (или объединить правила).

Нормально иметь два блока на один домен, если один слушает `:80` (redirect), а другой `:443` (proxy) — это не конфликт.

## 8. Celery: «потерялась отложенная отправка сертификата»

ETA-задача может потеряться при рестарте worker’а. Страховка — periodic-задача `send_due_certificates` (раз в минуту через `celery_beat`), которая догонит просроченные. Проверить, что `celery_beat` запущен:

```bash
docker compose -f docker-compose.server.yml ps celery_beat
docker compose -f docker-compose.server.yml logs --tail=100 celery_beat
```

## 9. `DJANGO_DEBUG=0` + `PAYMENTS_MODE=stub` = fail-fast

В `apps/api/gifts_api/settings.py` запрещено одновременно иметь `DJANGO_ENV=production` и `PAYMENTS_MODE=stub`. Для staging-окружения, близкого к проду, нужно `PAYMENTS_MODE=provider` + sandbox-креды провайдера (см. [DEPLOY_DOCKER.md §8](DEPLOY_DOCKER.md)).

## 10. Проверка деплоя

```bash
# текущий коммит
cd /srv/expera/production/app/repo
git rev-parse --short HEAD

# healthcheck наружу
curl -sS https://api.expera.ge/health/
curl -sS https://api-staging.expera.ge/health/

# healthcheck внутри контейнера
docker compose -f docker-compose.server.yml exec api \
  python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health/', timeout=2).read())"
```

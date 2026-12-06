# Деплой на удалённый сервер через Docker Compose

Сейчас в репозитории есть:
- dev compose: [docker-compose.yml](../../docker-compose.yml) (mount кода + `runserver`, удобно для разработки)
- server/prod compose: [docker-compose.server.yml](../../docker-compose.server.yml) (Gunicorn + отдельные `celery_worker` и `celery_beat`)

Ниже — минимальный рецепт, чтобы поднять **API + Celery + Postgres + Redis** на сервере.

## Почему dev и prod запуск отличаются

Это нормальная практика: дев и прод решают разные задачи.

**Dev (`docker-compose.yml`) оптимизирован под разработку:**
- Код примонтирован volume’ом (`./apps/api:/app`) — изменения видны сразу, без пересборки образа.
- API стартует через `python manage.py runserver` — быстрее и удобнее для дев-цикла.
- Celery запускается двумя сервисами (`celery_worker` + `celery_beat`), чтобы имена совпадали с сервером.

**Server/Prod (`docker-compose.server.yml`) оптимизирован под прод-надёжность:**
- Образ самодостаточный: код копируется в image (`apps/api/Dockerfile.prod`) — воспроизводимый деплой без “локальных” файлов.
- API стартует через Gunicorn — это рекомендуемый сервер для Django в проде.
- Celery разделён на два сервиса: `celery_worker` и `celery_beat` — так надёжнее и проще масштабировать (worker можно размножать, beat — один).
- Порты Postgres/Redis/API проброшены на `127.0.0.1` (а не на весь интернет) — наружу их обычно публикует Nginx.
- В entrypoint прод-API автоматически делаются миграции и `collectstatic`.

Примечание про entrypoint:
- Используется единый entrypoint, который **всегда** ждёт готовности Postgres (если `DJANGO_DB_ENGINE=postgres`).
- Миграции и `collectstatic` включаются переменными окружения (по сервису):
	- `DJANGO_RUN_MIGRATIONS=1`
	- `DJANGO_COLLECTSTATIC=1`

Это нужно, чтобы один и тот же image можно было использовать для `api`, `celery_worker`, `celery_beat`, при этом миграции выполнялись только там, где нужно.

Если попытаться “сделать один compose на всё”, обычно получается либо неудобно в деве (каждый раз rebuild), либо небезопасно/ненадёжно в проде (runserver, mount кода).

## 1) Установить Docker

На Ubuntu/Debian обычно:
- установить Docker Engine
- установить `docker compose` plugin

(Команды зависят от ОС — используй официальную инструкцию Docker.)

Проверка:
```bash
docker --version
docker compose version
```

## 2) Подготовить .env для docker compose

В каталоге с репозиторием на сервере создай файл `.env` (рядом с `docker-compose.server.yml`).

Базовый шаблон можно взять из [env/api.example.env](../../env/api.example.env) и заполнить прод-значениями.

Минимальный набор (пример):

```dotenv
DJANGO_ENV=staging
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=change-me-please
DJANGO_ALLOWED_HOSTS=api.example.com
PUBLIC_WEB_BASE_URL=https://example.com

# Postgres in compose
POSTGRES_DB=gifts
POSTGRES_USER=gifts
POSTGRES_PASSWORD=change-me
POSTGRES_PORT=5432

# Redis in compose
REDIS_PORT=6379
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

# Media
DJANGO_MEDIA_STORAGE=cloudinary
CLOUDINARY_URL=cloudinary://...
CLOUDINARY_FOLDER=expera

# Email (пример для SMTP)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_HOST_USER=...
EMAIL_HOST_PASSWORD=...
EMAIL_USE_TLS=1
DEFAULT_FROM_EMAIL=noreply@expera.ge
CONTACT_FORM_NOTIFY_TO=support@expera.ge

# Certificates
CERTIFICATE_SEND_BUYER_COPY=1
# Voucher-mode: ваучер на одну услугу+партнёра, зафиксированные при покупке (без смены услуги,
# остатка и повторных активаций). Обратимый флаг. Включить (=1) к моменту подачи на эквайринг.
CERTIFICATE_VOUCHER_MODE=0
# Pre-expiry email: напоминание Получателю за N дней до истечения (только Получателю).
# По умолчанию выключено. SUPPORT_EMAIL подставляется в письма.
CERTIFICATE_PRE_EXPIRY_ENABLED=0
CERTIFICATE_PRE_EXPIRY_DAYS=30
SUPPORT_EMAIL=support@expera.ge

# IP клиента за прокси. =1 только за Cloudflare (IP берётся из CF-Connecting-IP,
# сырой X-Forwarded-For игнорируется — иначе обход IP-троттла на /payments/start/).
# Дополнительно на проде запереть origin на IP-диапазоны Cloudflare.
TRUST_PROXY_HEADERS=1

# Payments
# Production-like staging (реальная интеграция):
# PAYMENTS_MODE=provider
# PAYMENTS_PROVIDER=tbc
# PAYMENTS_ENV=sandbox
# PAYMENTS_TBC_API_KEY=...
# PAYMENTS_TBC_CLIENT_ID=...
# PAYMENTS_TBC_CLIENT_SECRET=...

# Staging/development stub (разрешено только если DJANGO_ENV=staging или development)
PAYMENTS_MODE=stub

# API bind
API_PORT=8000

# Partner flow (если используем партнёрский функционал портала)
# ВАЖНО: иначе API будет генерить partner-ссылки на localhost.
# Рекомендуется указывать БЕЗ /ru, чтобы смена defaultLocale не ломала ссылки.
PARTNER_PORTAL_BASE_URL=https://example.com
# Рекомендуется задать отдельный секрет. Если не задан — будет использован DJANGO_SECRET_KEY.
PARTNER_TOKEN_PEPPER=change-me

# Suggestions (если используем suggestions)
# Рекомендуется задать отдельный секрет. Если не задан — будет использован DJANGO_SECRET_KEY.
SUGGESTIONS_HASH_SALT=change-me

# CAPTCHA (если включаем CAPTCHA)
# CAPTCHA_ENABLED=1
# CAPTCHA_SECRET_KEY=...
```

### Откуда брать значения переменных

**`DJANGO_SECRET_KEY`**
- Это секрет, который нужно **один раз сгенерировать** для окружения и хранить в `.env` на сервере.
- Генерация (любой из вариантов):
	- `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`
	- `python -c "import secrets; print(secrets.token_urlsafe(64))"`

**`CELERY_RESULT_BACKEND`**
- Это **не секрет**, а URL хранилища результатов задач.
- В нашем проекте по умолчанию `CELERY_RESULT_BACKEND` берётся из `CELERY_BROKER_URL` (см. `apps/api/gifts_api/settings.py`).
- Поэтому он «опциональный» в смысле: если не задан — будет работать, используя тот же Redis.
- Практически на сервере проще явно выставить:
	- `CELERY_BROKER_URL=redis://redis:6379/0`
	- `CELERY_RESULT_BACKEND=redis://redis:6379/0`

### Важно про безопасность портов (Redis/Postgres)

Redis и Postgres **нельзя** публиковать в интернет.

Cloudflare проксирует только HTTP/HTTPS и **не защищает** открытые TCP-порты вроде `6379` (Redis) или `5432` (Postgres).

В `docker-compose.server.yml` порты Redis/Postgres публикуются только на `127.0.0.1`, это правильно.
Проверь, что на сервере:
- вы запускаете именно `docker-compose.server.yml`;
- в firewall (UFW/Hetzner firewall) закрыты входящие `6379` и `5432`.

Важно:
- `DJANGO_SECRET_KEY` и `POSTGRES_PASSWORD` должны быть секретами.
- `PUBLIC_WEB_BASE_URL` обязателен для ссылок в письмах.

## 3) Поднять сервисы

```bash
docker compose -f docker-compose.server.yml up -d --build
```

Проверка:
```bash
docker compose -f docker-compose.server.yml ps
```

Логи:
```bash
docker compose -f docker-compose.server.yml logs -f api
docker compose -f docker-compose.server.yml logs -f celery_worker
docker compose -f docker-compose.server.yml logs -f celery_beat
```

## 4) Подключить Nginx (рекомендуется)

Важно: этот шаг делается **не в репозитории**, а **на VPS** в конфиге Nginx.

### 4.1 Какой именно «конфиг» и какой файл редактировать

Если у тебя Ubuntu/Debian и установлен Nginx из apt, то чаще всего используется схема сайтов:

1) Ты создаёшь (или редактируешь) файл сайта:
- `/etc/nginx/sites-available/staging.expera.ge`

2) Включаешь сайт симлинком:
- `/etc/nginx/sites-enabled/staging.expera.ge`

3) Проверяешь и применяешь конфиг:
- `sudo nginx -t`
- `sudo systemctl reload nginx`

Если в твоей системе нет папок `sites-available/sites-enabled`, значит используется другой layout (например правка прямо в `/etc/nginx/nginx.conf` или в `/etc/nginx/conf.d/*.conf`). В таком случае логика та же: нужен блок `server { ... }`, который проксирует на `127.0.0.1:${API_PORT}`.

### 4.2 Куда вставлять «код из примера»

Код из примера (блок `server { ... }`) нужно вставить **внутрь файла сайта Nginx**, например:

- открыть `/etc/nginx/sites-available/staging.expera.ge`
- вставить туда целиком блок `server { ... }`
- заменить домены и порты под своё окружение (см. ниже)

### 4.3 Что значит «сюда поставь свой upstream/порт»

В примере есть строки вида:
- `proxy_pass http://127.0.0.1:3000;` (web)
- `proxy_pass http://127.0.0.1:8000;` (api)

Это и есть «сюда»: **в значение `proxy_pass`**.

Что подставлять:
- Для API почти всегда: `http://127.0.0.1:${API_PORT}` (например `http://127.0.0.1:8000`).
- Для web нужно подставить тот порт, на котором реально слушает Next.js на VPS.

Как узнать порты на VPS:
- `ss -ltnp | grep -E ':8000|:3000|:3001'` (покажет кто слушает порты)
- или `docker ps --format 'table {{.Names}}\t{{.Ports}}'` (если web тоже в Docker)

В `docker-compose.server.yml` API публикуется только на `127.0.0.1:${API_PORT}`.

Что это означает на практике:
- Внутри контейнера Django/Gunicorn слушает `0.0.0.0:8000`.
- Docker пробрасывает этот порт **на хост** как `127.0.0.1:${API_PORT} → 8000`.
- Поэтому API **недоступно напрямую из интернета** (это хорошо), но доступно локально на сервере.

Дальше типовой паттерн:
- Nginx на хосте слушает `80/443` (публично).
- Nginx проксирует запросы на локальный адрес `http://127.0.0.1:${API_PORT}`.

`API_PORT` берётся из `.env` рядом с `docker-compose.server.yml` (чаще всего `API_PORT=8000`).

### Вариант A: API и web на одном домене (рекомендуется)

Например внешний URL: `https://staging.expera.ge/api/...`

Минимальный пример Nginx (идея):

```nginx
server {
	listen 80;
	server_name staging.expera.ge;

	# Важно: по умолчанию Nginx режет тело запроса примерно до 1MB.
	# Для Django Admin (загрузка медиа) это часто приводит к 413 Request Entity Too Large.
	client_max_body_size 50m;

	# Web (Next.js) — сюда поставь свой upstream/порт
	location / {
		proxy_pass http://127.0.0.1:3000;
		proxy_set_header Host $host;
		proxy_set_header X-Real-IP $remote_addr;
		proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
		proxy_set_header X-Forwarded-Proto $scheme;
	}

	# API (Django)
	location /api/ {
		proxy_pass http://127.0.0.1:8000;
		proxy_set_header Host $host;
		proxy_set_header X-Real-IP $remote_addr;
		proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
		proxy_set_header X-Forwarded-Proto $scheme;
	}
}
```

### Вариант B: отдельный домен для API

Например внешний URL: `https://api-staging.expera.ge/...`

Важно про Cloudflare (частая ловушка):
- Universal SSL wildcard вида `*.expera.ge` покрывает только **одноуровневые** поддомены.
- Хостнеймы вида `api.staging.expera.ge` (двухуровневый поддомен) **не покрываются** таким wildcard на бесплатном тарифе.
- Поэтому для staging API проще всего использовать одноуровневый поддомен: `api-staging.expera.ge`.

```nginx
server {
	listen 80;
	server_name api-staging.expera.ge;

	# Важно: по умолчанию Nginx режет тело запроса примерно до 1MB.
	# Для Django Admin (загрузка медиа) это часто приводит к 413 Request Entity Too Large.
	client_max_body_size 50m;

	location / {
		proxy_pass http://127.0.0.1:8000;
		proxy_set_header Host $host;
		proxy_set_header X-Real-IP $remote_addr;
		proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
		proxy_set_header X-Forwarded-Proto $scheme;
	}
}
```

Примечание про Cloudflare Flexible:
- Если Cloudflare в режиме Flexible, до Nginx запрос приходит по HTTP.
- Чтобы Django корректно считал внешнюю схему `https`, Nginx должен отправлять `X-Forwarded-Proto`.

## 5) Обновление версии на сервере

Схема:
```bash
git pull

docker compose -f docker-compose.server.yml up -d --build
```

Миграции выполняются автоматически в entrypoint API.

## 6) Почему нужен `celery_beat`

Даже если ETA-задача (отложенная отправка) потеряется из-за рестарта, periodic-задача `send_due_certificates` (раз в минуту) догонит просроченную отправку.


### Нужно ли получать отдельный SSL-сертификат для staging?

Зависит от режима SSL в Cloudflare:

- **Flexible** (как у тебя сейчас):
	- Браузер → Cloudflare: HTTPS
	- Cloudflare → VPS: HTTP
	- **Сертификат на VPS не требуется**, но соединение до сервера не шифруется.

- **Full (strict)** (рекомендуется для production-like staging):
	- Cloudflare → VPS тоже по HTTPS.
	- На VPS нужен сертификат.
	- Самый простой вариант: **Cloudflare Origin Certificate** (бесплатный) для доменов `staging.*` / `api-staging.*`.

Отдельно про домены staging:
- Если используете Cloudflare Universal SSL, избегайте двухуровневых поддоменов для API (например `api.staging.expera.ge`).
- Рекомендуемый нейминг: `staging.expera.ge` (web) и `api-staging.expera.ge` (api).

Если в `nginx -t` видите предупреждение вида `conflicting server name ... on 0.0.0.0:80, ignored`:
- Это значит, что у вас **два** блока `server {}` с одинаковым `server_name` + `listen`.
- Nginx применит только один из них, второй проигнорирует.
- Решение: оставить один блок (или объединить правила) для этого домена/порта.

Примечание:
- Наличие двух блоков `server {}` для одного домена — это нормально, если один слушает `80` (и делает redirect), а второй слушает `443` (и проксирует). Это **не** про конфликт; конфликт — когда совпадают и `server_name`, и `listen` (ip:port).

Важно:
- SSL-сертификат выпускается **на домен/hostname**, а не «один на весь сервер». Один сертификат может покрывать несколько доменов (SAN) или wildcard.

### Почему Flexible — хуже (но допустимо временно)

- Трафик Cloudflare → VPS не шифруется.
- Любые открытые TCP-порты (Redis/Postgres) Cloudflare **не защищает**.

## 8) Переменные окружения (что реально обязательно)

Ниже — практический чеклист для **staging** (Docker Compose на VPS).

### Django / API

- `DJANGO_DEBUG=0`
- `DJANGO_SECRET_KEY=...` (сгенерировать один раз, см. выше)
- `DJANGO_ALLOWED_HOSTS=staging.example.com,api.staging.example.com`
- `DJANGO_CSRF_TRUSTED_ORIGINS=https://staging.example.com,https://api.staging.example.com` (если есть browser POST)
- `PUBLIC_WEB_BASE_URL=https://staging.example.com` (ссылки в письмах)

### Postgres / Redis в compose

- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`
- `CELERY_BROKER_URL=redis://redis:6379/0`
- (рекомендуется явно) `CELERY_RESULT_BACKEND=redis://redis:6379/0`

### Media

- staging (проще): `DJANGO_MEDIA_STORAGE=local`
- production-like: `DJANGO_MEDIA_STORAGE=cloudinary` + `CLOUDINARY_URL=...` + `CLOUDINARY_FOLDER=expera-staging`

### Email

- для тестов можно `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend` (письма в логи)
- для реальной доставки — SMTP или SendGrid (см. `env/api.example.env`)

### Payments (важно при `DJANGO_DEBUG=0`)

В `apps/api/gifts_api/settings.py` включён fail-fast: при `DJANGO_DEBUG=0` режим оплаты `stub` запрещён.

Для staging нужно минимум:
- `PAYMENTS_MODE=provider`
- `PAYMENTS_PROVIDER=tbc` (или `bog`, если используешь)
- `PAYMENTS_ENV=sandbox`
- для TBC: `PAYMENTS_TBC_API_KEY`, `PAYMENTS_TBC_CLIENT_ID`, `PAYMENTS_TBC_CLIENT_SECRET`

## 9) Автодеплой через GitHub Actions (staging / production)

Рекомендуемая схема веток:
- `main` → production
- `staging` → staging
- feature-ветки → PR в `staging` → после проверки PR из `staging` в `main`

Если сейчас у вас ветка `develop`, проще всего **переименовать её в `staging`** (или создать `staging` и сделать `develop` промежуточной для разработки). По индустриальному конвеншену чаще используют `staging`, чем `stage`.

### Структура каталогов на VPS

У вас уже есть:
- `/srv/expera/staging`
- `/srv/expera/production`

Рекомендуемая структура:
- `/srv/expera/staging/app/repo` — репозиторий (git)
- `/srv/expera/production/app/repo` — репозиторий (git)

В каждом каталоге хранится свой `.env` (не коммитим в git).

### ВАЖНО: изоляция окружений на одном VPS

Docker Compose по умолчанию берёт имя проекта из названия директории. Оба репозитория лежат в директории `repo`, поэтому без явного указания они получают одинаковое имя проекта `repo`. Это приводит к тому, что контейнеры и тома разных окружений **конфликтуют и перезаписывают друг друга**.

Обязательно добавить в `.env` каждого окружения:

```dotenv
# staging
COMPOSE_PROJECT_NAME=staging

# production
COMPOSE_PROJECT_NAME=production
```

Это гарантирует изолированные имена контейнеров (`staging-api-1` / `production-api-1`) и томов (`staging_postgres_data` / `production_postgres_data`).

### Что делает GitHub Action

По пушу в ветку:
- SSH на VPS
- `git pull`
- `docker compose -f docker-compose.server.yml up -d --build --remove-orphans`

### Настройка GitHub Environments и Secrets

Создай в GitHub два Environment:
- `staging`
- `production`

В каждом Environment добавь secrets:
- `SSH_HOST` — IP или hostname VPS
- `SSH_USER` — обычно `deploy`
- `SSH_PRIVATE_KEY` — приватный ключ для SSH (только для деплоя)
- `DEPLOY_PATH` — путь к репо на сервере:
	- staging: `/srv/expera/staging/app/repo`
	- production: `/srv/expera/production/app/repo`

После этого workflow’ы из `.github/workflows/` начнут деплоить автоматически.

Для каждого окружения нужен **отдельный SSH-ключ**:
- Генерируется на локальной машине: `ssh-keygen -t ed25519 -f ~/.ssh/expera/gh_actions_production -C "github-actions-production"`
- Публичный ключ добавляется в `~/.ssh/authorized_keys` на VPS
- Приватный ключ вставляется в GitHub → Environment secret `SSH_PRIVATE_KEY`

### Если web на Vercel: как привязать `main` и `staging`

Если фронтенд (Next.js) деплоится на Vercel, а бэкенд — на VPS, важно **согласовать ветки и окружения**:

1) В Vercel открой Project Settings → Git и выставь **Production Branch = `main`**.

2) В Vercel Project Settings → Environments:
- В строке **Production** в поле Branch Tracking должно быть `main`.
- Для staging есть два варианта:
	- Простой: использовать **Preview**-деплои от ветки `staging` (любая не-production ветка по умолчанию уходит в Preview).
	- Более явный (если доступно в вашем тарифе): нажать **Create Environment** и создать окружение `staging` с **Branch Tracking = `staging`**, затем привязать к нему staging-домен.

3) Environment Variables на Vercel задавай **по окружениям** (Production / Preview / Staging), чтобы, например, API-адрес отличался:
- production: `NEXT_PUBLIC_API_BASE_URL=https://api.expera.ge`
- staging: `NEXT_PUBLIC_API_BASE_URL=https://api-staging.expera.ge`

Если у вас исторически была ветка `develop`, то либо переименуй её в `staging`, либо оставь `develop` для разработки, а `staging` — как «ветка для стенда».

## 10) Бэкапы Postgres

На VPS настроены автоматические бэкапы через cron + `pg_dump`.

### Скрипты

- `/usr/local/bin/pgdump-production.sh` — дамп продакшн БД
- `/usr/local/bin/pgdump-staging.sh` — дамп стейджинг БД

Бэкапы сохраняются в:
- `/srv/expera/backups/production/` — хранится 14 дней, ежедневно
- `/srv/expera/backups/staging/` — хранится 30 дней, еженедельно (воскресенье)

### Расписание cron (`crontab -l` от пользователя `deploy`)

```
15 3 * * *   /usr/local/bin/pgdump-production.sh >/dev/null 2>&1
0  3 * * 0   /usr/local/bin/pgdump-staging.sh >/dev/null 2>&1
```

### Восстановление из бэкапа

```bash
# Найти нужный файл
ls -lh /srv/expera/backups/production/

# Восстановить
cd /srv/expera/production/app/repo
gunzip -c /srv/expera/backups/production/gifts-YYYY-MM-DD_HH-MM-SS.sql.gz | \
  docker compose -f docker-compose.server.yml exec -T postgres \
  psql -U gifts gifts
```

### Важно

Бэкапы хранятся только локально на VPS. Для надёжности рекомендуется настроить репликацию на внешнее хранилище (S3/Backblaze) — это технический долг.

# Демо-стенд (портфолио)

Expera закрыта до запуска (см. PROJECT_CLOSURE.md) и работает как демо
с вымышленными данными: весь функционал на месте, оплата — через тестовый банк, письма — в лог.
Адрес: **https://expera.mluk.dev**.

Что делает демо-режим в коде — [AI_CONTEXT.md](../AI_CONTEXT.md), раздел «Демо-стенд».

## Устройство

```
Caddy (общий на сервере, 80/443, TLS сам) ─┬─ /admin, /static ──► 127.0.0.1:8100 ─► api (gunicorn)
                                            └─ всё остальное ──► 127.0.0.1:3100 ─► web (Next standalone)
                                                                                      └─ /api/* ─► http://api:8000
api, celery_worker, celery_beat, postgres, redis — compose-проект expera-demo (docker-compose.demo.yml)
медиа — личный Cloudinary, папка expera-demo
```

- **Сервер общий** с другим проектом (Caddy из его compose-проекта `edge`, сайты в
  `/etc/caddy/sites/`). Демо добавляет туда один файл и больше ничего не трогает: свои
  контейнеры, тома и порты (`8100`, `3100`, только на `127.0.0.1`).
- **Браузер ходит только на `expera.mluk.dev`.** Запросы `/api/*` проксирует Next (как раньше на
  Vercel), напрямую в Django — только админка и её статика.
- **IP посетителя.** Caddy кладёт адрес клиента в `CF-Connecting-IP` (затирая присланный), Next
  пробрасывает его в API, `TRUST_PROXY_HEADERS=1`. Без этого лимиты покупок по IP были бы общими
  на всех посетителей.
- **Медиа — только Cloudinary.** Django строит абсолютные URL от хоста запроса, а запросы приходят
  из Next с внутренним хостом `api:8000`; URL Cloudinary абсолютные и этого не замечают. С
  `DJANGO_MEDIA_STORAGE=local` картинки не откроются.
- **Ночной сброс** — `celery beat` в 04:00 (Тбилиси) запускает `seed_demo --skip-catalog`: сценарии
  заново, всё созданное посетителями (сертификаты, заказы, отзывы, обращения, файлы в хранилище)
  удаляется. Каталог и его фото не трогаются.
- **Админка** — `/admin` за basic auth в Caddy, затем вход Django.
- **Индексация закрыта** meta `noindex` и заголовком `X-Robots-Tag` (Next и Caddy). `robots.txt`
  при этом обход **разрешает**: с `Disallow` краулеры превью (LinkedIn и др.) не соберут карточку
  ссылки из поста, а Google, не видя `noindex`, может проиндексировать адрес по внешним ссылкам.

## Что нужно до первого запуска

1. **DNS.** В зоне `mluk.dev` (Cloudflare) A-запись `expera` → IP сервера, **DNS only** (серое
   облако): сертификат выпускает Caddy, а `CF-Connecting-IP` ставит он же.
2. **Cloudinary.** Личный аккаунт: Settings → Security → включить «Allow delivery of PDF and ZIP
   files» (PDF сертификатов и договоров читаются обратно из хранилища). Нужен `CLOUDINARY_URL`.
3. **Секреты.** `openssl rand -hex 32` для `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`,
   `PARTNER_TOKEN_PEPPER`, `SUGGESTIONS_HASH_SALT`, `WEB_REVALIDATE_SECRET`. Копию `.env` хранить
   в менеджере паролей: на сервере — единственный экземпляр.

## Первый запуск

Команды — от пользователя `deploy`, из корня demo-checkout'а.

```bash
sudo mkdir -p /srv/expera-demo && sudo chown deploy:deploy /srv/expera-demo
git clone <repo-url> /srv/expera-demo/app/repo
cd /srv/expera-demo/app/repo

cp env/api.demo.env .env                                  # затем заполнить CHANGE_ME__*
cp env/web.demo.env apps/web/.env.production.local        # публичные NEXT_PUBLIC_*, секретов нет

docker compose -f docker-compose.demo.yml up -d --build   # первая сборка — несколько минут
docker compose -f docker-compose.demo.yml ps              # api — healthy, остальные — Up

docker compose -f docker-compose.demo.yml exec api python manage.py seed_demo   # каталог + фото + сценарии
docker compose -f docker-compose.demo.yml exec api python manage.py createsuperuser
```

Сайт в Caddy (каталог `/etc/caddy` принадлежит root). `/admin` закрыт basic auth: логин и хеш
пароля лежат на сервере, вне git. Пароль — не тот, что у суперпользователя Django.

```bash
cd /srv/expera-demo/app/repo
sudo cp deploy/demo/expera.mluk.dev.caddy /etc/caddy/sites/
hash=$(docker run --rm caddy:2.11 caddy hash-password --plaintext '<пароль>')
printf 'basic_auth {\n\t%s %s\n}\n' <логин> "$hash" | sudo tee /etc/caddy/auth/expera-demo-admin.caddy >/dev/null
cd /srv/mytale/edge
docker compose exec caddy caddy validate --config /etc/caddy/Caddyfile
docker compose exec caddy caddy reload --config /etc/caddy/Caddyfile
```

DNS-запись должна резолвиться до `reload`: Caddy сразу запрашивает сертификат.

## Проверка

```bash
curl -sI https://expera.mluk.dev/ru | grep -i -E '^HTTP|x-robots'   # 200 и noindex
curl -s https://expera.mluk.dev/robots.txt                          # Allow: / (запрет — в noindex)
curl -sL https://expera.mluk.dev/api/demo/links/ | head -c 200      # ссылки демо-меню
cd /srv/expera-demo/app/repo
docker compose -f docker-compose.demo.yml logs --tail 50 celery_worker   # письма — в лог, не наружу
```

В браузере: покупка через тестовый банк → сертификат → активация → «Кабинет партнёра» из демо-меню.

## Обновление

```bash
cd /srv/expera-demo/app/repo
git pull
docker compose -f docker-compose.demo.yml up -d --build
```

Миграции применяются при старте `api`. NEXT_PUBLIC_* вшиваются при сборке: после правки
`apps/web/.env.production.local` нужен `--build`.

## Ручной сброс и фото

```bash
cd /srv/expera-demo/app/repo
docker compose -f docker-compose.demo.yml exec api python manage.py seed_demo --skip-catalog   # сценарии заново
docker compose -f docker-compose.demo.yml exec api python manage.py seed_demo_media           # фото услугам без галереи
```

## Каталог

Каталог демо — фикстура `apps/api/demo/fixtures/catalog.json`: услуги, партнёры, варианты, отзывы,
фото (пути в Cloudinary, папка `expera-demo`). `seed_demo` на пустой базе загружает её; справочники
(города, категории, подкатегории, теги), которые уже создали миграции, сопоставляются по слагу.

Крупные правки каталога делаются в админке, затем фиксируются выгрузкой — локально или на стенде:

```bash
docker compose -f docker-compose.demo.yml exec api python manage.py export_demo_catalog
```

Файлы фото для первичного наполнения — `apps/api/demo/fixtures/catalog/` (CC0 / Public Domain,
источники — `CREDITS.md`); `seed_demo_media` грузит их только в услуги без галереи.

## Снос

```bash
sudo rm /etc/caddy/sites/expera.mluk.dev.caddy
cd /srv/mytale/edge && docker compose exec caddy caddy reload --config /etc/caddy/Caddyfile
cd /srv/expera-demo/app/repo && docker compose -f docker-compose.demo.yml down -v   # -v удаляет БД демо
docker image rm expera-demo-api:latest expera-demo-web:latest
rm -rf /srv/expera-demo
```

Файлы в Cloudinary (папка `expera-demo`) удаляются отдельно — в консоли Cloudinary.

## Подводные камни

- **Cloudinary общий для локального стенда и сервера** (папка `expera-demo`): каталог настраивается
  локально, а фикстура ссылается на те же файлы. Удаление фото в админке файл в Cloudinary не
  удаляет, поэтому локальные правки прод не ломают. **`cleanup_cloudinary_orphans` локально не
  запускать**: фото, на которые ссылается только база сервера, он сочтёт сиротами и удалит.

- **Node для сборки веба закреплён на 24.14.0** (`apps/web/Dockerfile`): на 24.22 Turbopack падает
  на `next/font/google` с «next/font/google queries have exactly one entry».
- **Docker Desktop под WSL:** `network_mode: host` — это сеть виртуальной машины Docker, а не WSL.
  Для локальной репетиции Caddy запускать в обычной сети с upstream `host.docker.internal`.
- **`.dockerignore` в корне обязателен:** контекст сборки — весь монорепо, без него в Docker
  уезжают `node_modules` и сборки Next.

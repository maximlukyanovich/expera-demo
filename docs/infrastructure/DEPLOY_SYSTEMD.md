# Деплой API + Celery на сервере без Docker (systemd)

> ⚠️ **Не актуально.** Продакшн и staging сейчас деплоятся через Docker Compose — см. [DEPLOY_DOCKER.md](DEPLOY_DOCKER.md). Этот документ сохранён как справочный рецепт «если бы деплоили на bare metal». Systemd unit-файлы в [systemd/](systemd/) — тоже не используются.

Этот документ — практический рецепт, как включить **Django API** и фоновые задачи **Celery** (отложенная отправка сертификатов по `valid_from`) на обычном Linux-сервере через **systemd**.

Ключевая мысль: в проде нужны **3 процесса**:
- API (Gunicorn)
- Celery worker (исполняет задачи)
- Celery beat (планировщик periodic-задач; нужен для failsafe `send_due_certificates`)

## 0) Что должно быть на сервере

- Python 3 (рекомендуется 3.11+)
- Redis (как брокер Celery)
- Postgres (локально или managed) или SQLite (не рекомендуется для прод)
- Nginx (рекомендуется) как reverse proxy перед Gunicorn

Если Redis/Postgres — системные сервисы, убедись, что они автозапускаются при ребуте.

## 1) Развёртывание кода и виртуального окружения

Примерная схема директорий (ты можешь выбрать свою):
- проект лежит в каталоге `PROJECT_DIR`
- venv лежит в `VENV_DIR`

Шаги:

1) Склонируй/обнови репозиторий на сервере.

2) Создай виртуальное окружение и поставь зависимости API:

```bash
python3 -m venv VENV_DIR
VENV_DIR/bin/python -m pip install -U pip
VENV_DIR/bin/python -m pip install -r apps/api/requirements.txt
```

## 2) Конфигурация окружения (.env)

Django читает переменные из файла .env в директории API (см. [env/api.example.env](../../env/api.example.env)).

На сервере сделай копию и заполни реальные значения:

```bash
cp env/api.example.env apps/api/.env
```

Минимум, что обычно нужно в проде:
- `DJANGO_DEBUG=0`
- `DJANGO_SECRET_KEY=...` (случайная строка)
- `DJANGO_ALLOWED_HOSTS=your-domain.com,api.your-domain.com`
- База:
  - либо `DATABASE_URL=postgres://...` (managed Postgres)
  - либо `DJANGO_DB_ENGINE=postgres` + `POSTGRES_*` (если свой Postgres)
- Email (SMTP или SendGrid через Anymail) — см. [apps/api/docs/RUN.md](apps/api/docs/RUN.md)
- `PUBLIC_WEB_BASE_URL=https://your-domain.com` (нужно для ссылок в email)
- Celery:
  - `CELERY_BROKER_URL=redis://127.0.0.1:6379/0`
  - (опционально) `CELERY_RESULT_BACKEND=redis://127.0.0.1:6379/0`

Важно:
- Если используешь Cloudinary, выставь `DJANGO_MEDIA_STORAGE=cloudinary` и `CLOUDINARY_URL`.
- Timezone берётся из `DJANGO_TIME_ZONE` (по умолчанию `Asia/Tbilisi`).

## 3) Миграции и статика

Запусти миграции (из корня репозитория):

```bash
VENV_DIR/bin/python apps/api/manage.py migrate
```

Собери статику (нужно для админки и статики Django):

```bash
VENV_DIR/bin/python apps/api/manage.py collectstatic --noinput
```

(Опционально) Создай админа:

```bash
VENV_DIR/bin/python apps/api/manage.py createsuperuser
```

## 4) systemd unit’ы

В репозитории лежат готовые шаблоны:
- [systemd/gifts-api.service](systemd/gifts-api.service)
- [systemd/gifts-celery-worker.service](systemd/gifts-celery-worker.service)
- [systemd/gifts-celery-beat.service](systemd/gifts-celery-beat.service)

Тебе нужно:
1) Скопировать их на сервер в systemd (обычно `/etc/systemd/system/`).
2) Внутри файлов заменить `PROJECT_DIR` и `VENV_DIR` на реальные пути.

После этого:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now gifts-api.service
sudo systemctl enable --now gifts-celery-worker.service
sudo systemctl enable --now gifts-celery-beat.service
```

Проверка статуса:

```bash
systemctl status gifts-api.service
systemctl status gifts-celery-worker.service
systemctl status gifts-celery-beat.service
```

Логи:

```bash
journalctl -u gifts-api.service -f
journalctl -u gifts-celery-worker.service -f
journalctl -u gifts-celery-beat.service -f
```

## 5) Smoke-проверка отложенной отправки

Самый быстрый способ:
- Временно включи `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend`.
- Купи сертификат с `valid_from` на +2 минуты.
- Убедись, что примерно в `valid_from` лог Celery worker показывает отправку.

Локальный пример запроса см. в [apps/api/docs/RUN.md](apps/api/docs/RUN.md).

## 6) Типичные ошибки

- Celery не отправляет письма вообще:
  - не запущены `gifts-celery-worker.service` и/или `gifts-celery-beat.service`
  - неверный `CELERY_BROKER_URL` (Redis недоступен)

- Письма не доходят:
  - неверные SMTP/SendGrid настройки (смотри логи Celery)

- Отложенная отправка “пропала” после рестарта:
  - beat должен быть запущен постоянно — он раз в минуту подбирает просроченные отправки.


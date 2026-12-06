#!/usr/bin/env sh
set -eu

if [ "$#" -eq 0 ]; then
    echo "ERROR: no command provided to entrypoint" >&2
    exit 1
fi

DJANGO_DB_ENGINE="${DJANGO_DB_ENGINE:-sqlite}"
DJANGO_WAIT_FOR_DB="${DJANGO_WAIT_FOR_DB:-1}"
DJANGO_DB_WAIT_TIMEOUT_SECONDS="${DJANGO_DB_WAIT_TIMEOUT_SECONDS:-60}"
DJANGO_DB_WAIT_INTERVAL_SECONDS="${DJANGO_DB_WAIT_INTERVAL_SECONDS:-0.5}"

DJANGO_RUN_MIGRATIONS="${DJANGO_RUN_MIGRATIONS:-0}"
DJANGO_COLLECTSTATIC="${DJANGO_COLLECTSTATIC:-0}"

wait_for_db() {
    if [ "$DJANGO_DB_ENGINE" != "postgres" ]; then
        return 0
    fi

    if [ "$DJANGO_WAIT_FOR_DB" != "1" ]; then
        return 0
    fi

    echo "Waiting for Postgres (Django DB connection check, timeout=${DJANGO_DB_WAIT_TIMEOUT_SECONDS}s)..."
    python - <<'PY'
import os
import time

timeout_seconds = int(os.getenv("DJANGO_DB_WAIT_TIMEOUT_SECONDS", "60"))
interval_seconds = float(os.getenv("DJANGO_DB_WAIT_INTERVAL_SECONDS", "0.5"))

os.environ.setdefault(
        "DJANGO_SETTINGS_MODULE",
        os.getenv("DJANGO_SETTINGS_MODULE", "gifts_api.settings"),
)

import django
from django.db import connections
from django.db.utils import OperationalError

django.setup()

deadline = time.time() + timeout_seconds
last_error = None

while time.time() < deadline:
        try:
                with connections["default"].cursor() as cursor:
                        cursor.execute("SELECT 1")
                print("Postgres is ready")
                raise SystemExit(0)
        except OperationalError as exc:
                last_error = exc
                time.sleep(interval_seconds)

raise SystemExit(f"Postgres not ready after {timeout_seconds}s: {last_error!r}")
PY
}

run_migrations() {
    if [ "$DJANGO_RUN_MIGRATIONS" != "1" ]; then
        return 0
    fi
    echo "Running Django migrations..."
    python manage.py migrate --noinput
}

collect_static() {
    if [ "$DJANGO_COLLECTSTATIC" != "1" ]; then
        return 0
    fi
    echo "Collecting static files..."
    python manage.py collectstatic --noinput
}

wait_for_db

# Важно: миграции выполняем ДО старта сервера/воркеров.
run_migrations
collect_static

exec "$@"

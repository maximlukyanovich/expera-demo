"""Фоновые задачи каталога: сброс кеша витрины после правок в админке.

Страница услуги на Vercel отдаётся из ISR (`revalidate = 3600`), а ответы API
лежат в Data Cache с тем же сроком. Без явного сброса правка из админки
становится видна только через час, причём первый заход после истечения срока всё
равно получает старую версию — обновление приезжает фоном. Для оператора это
выглядит как «сохранил, а на сайте по-прежнему старое».

Запрос идёт фоном, а не прямо в сигнале: недоступный фронт не должен ни ронять,
ни подвешивать сохранение в админке.
"""

from __future__ import annotations

import requests
from celery import shared_task
from celery.utils.log import get_task_logger
from django.conf import settings


logger = get_task_logger(__name__)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=30,
    retry_backoff=True,
)
def revalidate_experience(self, slug: str) -> None:
    """Просит витрину пересобрать страницу услуги и списки каталога."""

    secret = (getattr(settings, "WEB_REVALIDATE_SECRET", "") or "").strip()
    if not secret:
        # Штатная ситуация для локальной разработки: секрет не задан — сброс не нужен.
        logger.debug("revalidate skipped: WEB_REVALIDATE_SECRET is not set")
        return

    slug = (slug or "").strip()
    if not slug:
        return

    url = f"{settings.PUBLIC_WEB_BASE_URL}/api/revalidate"
    try:
        response = requests.post(
            url,
            json={"slug": slug},
            headers={"X-Revalidate-Secret": secret},
            timeout=getattr(settings, "WEB_REVALIDATE_TIMEOUT_SECONDS", 5),
        )
        response.raise_for_status()
    except requests.RequestException as error:
        # Ретраим: витрина могла деплоиться. Исчерпали попытки — пишем в лог и
        # отпускаем: кеш всё равно истечёт сам, терять задачу насовсем незачем.
        logger.warning("revalidate failed for slug=%s: %s", slug, error)
        try:
            self.retry(exc=error)
        except self.MaxRetriesExceededError:
            logger.error("revalidate gave up for slug=%s", slug)
        return

    logger.info("revalidate requested for slug=%s", slug)

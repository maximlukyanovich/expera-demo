"""Сетевые утилиты уровня проекта (кросс-каттинг), чтобы не дублировать по приложениям."""

from __future__ import annotations

from django.conf import settings


def get_client_ip(request) -> str:
    """Возвращает IP клиента (или "" если неизвестен) с учётом доверенного прокси.

    За Cloudflare реальный IP клиента — в заголовке ``CF-Connecting-IP`` (его
    выставляет Cloudflare и вычищает клиентский ввод). Сырому ``X-Forwarded-For``
    **не доверяем**: за CF его можно подделать в обход прокси и обойти IP-троттл/
    velocity (напр. на ``/payments/start/``).

    - ``TRUST_PROXY_HEADERS=1`` (прод/стейджинг за Cloudflare): берём
      ``CF-Connecting-IP``, иначе — ``REMOTE_ADDR``.
    - ``TRUST_PROXY_HEADERS=0`` (dev/локально, без доверенного прокси): только
      ``REMOTE_ADDR``.

    Дополнительно на проде origin должен быть заперт на IP-диапазоны Cloudflare
    (иначе можно достучаться напрямую в обход CF) — см. docs/infrastructure.
    """
    if getattr(settings, "TRUST_PROXY_HEADERS", False):
        cf_ip = (request.META.get("HTTP_CF_CONNECTING_IP") or "").strip()
        if cf_ip:
            return cf_ip
    return request.META.get("REMOTE_ADDR", "") or ""

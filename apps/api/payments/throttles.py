from rest_framework.throttling import SimpleRateThrottle

from .utils import get_client_ip


class PaymentStartRateThrottle(SimpleRateThrottle):
    """Per-IP burst-лимит на старт оплаты (AML/антифрод).

    Ключ — клиентский IP; лимит задаётся через
    ``DEFAULT_THROTTLE_RATES["payment_start"]`` (env ``PAYMENTS_START_RATE``).
    Для консистентности между gunicorn-воркерами нужен общий кэш (Redis);
    без него троттл работает best-effort пер-воркер. Основная страховка —
    БД-velocity-лимитер (см. services/rate_limiter.py).
    """

    scope = "payment_start"

    def get_cache_key(self, request, view):
        ident = get_client_ip(request)
        if not ident:
            return None
        return self.cache_format % {"scope": self.scope, "ident": ident}

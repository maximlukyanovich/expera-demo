from dataclasses import dataclass
from datetime import timedelta

from django.utils import timezone

from payments.models import Order, OrderStatus


@dataclass(frozen=True)
class RateLimitError(Exception):
    code: str
    message: str


# Считаем только заказы с реальным намерением оплаты, а НЕ брошенные CREATED
# (пользователь мог закрыть страницу банка и повторить). Иначе легитимные
# повторы блокировались бы. Абьюз без оплаты ловят burst-троттл и CAPTCHA.
_COUNTED_STATUSES = (OrderStatus.PENDING, OrderStatus.PAID)


class PaymentVelocityLimiter:
    """Velocity/суточные лимиты на старт оплаты по email и по IP (по БД).

    Консистентен между воркерами (в отличие от кэш-троттла). Скользящее окно —
    паттерн из ``suggestions.services.rate_limiter``, но с двумя осями (email+IP)
    и отдельными кодами ошибок.
    """

    def __init__(self, *, email_hourly: int, email_daily: int, ip_hourly: int, ip_daily: int):
        self.email_hourly = email_hourly
        self.email_daily = email_daily
        self.ip_hourly = ip_hourly
        self.ip_daily = ip_daily

    def check(self, *, buyer_email: str, ip_hash: str, now=None) -> None:
        if now is None:
            now = timezone.now()
        hour_start = now - timedelta(hours=1)
        day_start = now - timedelta(days=1)

        base = Order.objects.filter(status__in=_COUNTED_STATUSES)

        if buyer_email:
            email_qs = base.filter(buyer_email=buyer_email)
            if email_qs.filter(created_at__gte=hour_start).count() >= self.email_hourly:
                raise RateLimitError(
                    code="email_rate_limit_hourly",
                    message="Слишком много заказов с этого email за последний час.",
                )
            if email_qs.filter(created_at__gte=day_start).count() >= self.email_daily:
                raise RateLimitError(
                    code="email_rate_limit_daily",
                    message="Слишком много заказов с этого email за последние сутки.",
                )

        if ip_hash:
            ip_qs = base.filter(ip_hash=ip_hash)
            if ip_qs.filter(created_at__gte=hour_start).count() >= self.ip_hourly:
                raise RateLimitError(
                    code="ip_rate_limit_hourly",
                    message="Слишком много заказов с этого адреса за последний час.",
                )
            if ip_qs.filter(created_at__gte=day_start).count() >= self.ip_daily:
                raise RateLimitError(
                    code="ip_rate_limit_daily",
                    message="Слишком много заказов с этого адреса за последние сутки.",
                )

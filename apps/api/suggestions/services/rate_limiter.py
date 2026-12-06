from dataclasses import dataclass
from datetime import timedelta

from django.utils import timezone

from suggestions.models import SuggestionVote


@dataclass(frozen=True)
class RateLimitError(Exception):
    code: str
    message: str


class BaseRateLimiter:
    def check_ip_limits(self, ip_hash: str, now=None) -> None:
        raise NotImplementedError


class DatabaseRateLimiter(BaseRateLimiter):
    """Rate limiter на БД.

    При росте нагрузки (>5–10k голосов в день) заменяем на Redis:
    - atomic counters с TTL
    - sliding window rate limiting
    - кэширование interest_level
    - антифрод-флаги

    Контракт класса сохранится, бизнес-логика в представлениях не изменится.
    """

    def __init__(self, hourly_limit: int, daily_limit: int):
        self.hourly_limit = hourly_limit
        self.daily_limit = daily_limit

    def check_ip_limits(self, ip_hash: str, now=None) -> None:
        if now is None:
            now = timezone.now()

        hour_start = now - timedelta(hours=1)
        day_start = now - timedelta(days=1)

        hourly_count = SuggestionVote.objects.filter(
            ip_hash=ip_hash,
            created_at__gte=hour_start,
        ).count()
        if hourly_count >= self.hourly_limit:
            raise RateLimitError(
                code="ip_rate_limit_hourly",
                message="Слишком много запросов с этого IP за последний час.",
            )

        daily_count = SuggestionVote.objects.filter(
            ip_hash=ip_hash,
            created_at__gte=day_start,
        ).count()
        if daily_count >= self.daily_limit:
            raise RateLimitError(
                code="ip_rate_limit_daily",
                message="Слишком много запросов с этого IP за последние сутки.",
            )

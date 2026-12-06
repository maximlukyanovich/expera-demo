import calendar
from datetime import date, datetime, time

from django.utils import timezone


def add_months(value: date, months: int) -> date:
    """Добавляет месяцы к дате, корректно обрабатывая конец месяца (например, 31-е)."""

    month_index = (value.month - 1) + months
    year = value.year + (month_index // 12)
    month = (month_index % 12) + 1
    last_day = calendar.monthrange(year, month)[1]
    day = min(value.day, last_day)
    return date(year, month, day)


def compute_certificate_expires_at(valid_from: datetime) -> datetime:
    """expires_at считается как valid_from + 12 месяцев (с сохранением времени).

    День месяца корректируется (например, 31-е → последний день целевого месяца).
    """

    expires_date = add_months(valid_from.date(), 12)
    expires_time = time(
        hour=valid_from.hour,
        minute=valid_from.minute,
        second=valid_from.second,
    )
    naive = datetime.combine(expires_date, expires_time)
    tz = valid_from.tzinfo or timezone.get_current_timezone()
    return timezone.make_aware(naive, timezone=tz)

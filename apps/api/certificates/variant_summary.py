"""Читабельное описание комбинации для PDF и инвойса.

Документы рендерятся не в локали процесса, поэтому язык всегда передаётся явно.
Источник — снапшот на сертификате: он не меняется, даже если партнёр потом
переименует формат или поправит продолжительность. Фолбэк на живую опцию нужен
только для сертификатов, выпущенных до появления снапшота.
"""

_DURATION_UNITS = {
    "ru": ("ч", "мин"),
    "en": ("h", "min"),
    "ka": ("სთ", "წთ"),
}

_FORMAT_LABEL = {
    "ru": "Формат",
    "en": "Format",
    "ka": "ფორმატი",
}

_DURATION_LABEL = {
    "ru": "Продолжительность",
    "en": "Duration",
    "ka": "ხანგრძლივობა",
}


def format_duration(minutes, locale: str) -> str:
    """«150» → «2 ч 30 мин». Пустая строка, если продолжительности нет."""
    if not minutes:
        return ""

    hours_short, minutes_short = _DURATION_UNITS.get(locale, _DURATION_UNITS["en"])
    hours, rest = divmod(int(minutes), 60)

    parts = []
    if hours:
        parts.append(f"{hours} {hours_short}")
    if rest or not hours:
        parts.append(f"{rest} {minutes_short}")
    return " ".join(parts)


def duration_label(locale: str) -> str:
    return _DURATION_LABEL.get(locale, _DURATION_LABEL["en"])


def variant_snapshot(certificate, *, use_selected: bool) -> dict:
    """Снапшот комбинации с фолбэком на подаренную и на живую опцию."""
    if use_selected:
        snapshot = getattr(certificate, "selected_experience_variant_snapshot", None) or {}
        if snapshot:
            return snapshot

    snapshot = getattr(certificate, "gifted_experience_variant_snapshot", None) or {}
    if snapshot:
        return snapshot

    option = getattr(certificate, "selected_experience_option", None)
    if option is None:
        return {}

    # Legacy-сертификат до бэкфилла: читаем живую опцию.
    from catalog.utils import experience_option_variant_snapshot

    return experience_option_variant_snapshot(option)


def group_label(snapshot: dict, locale: str) -> str:
    """Подпись раздела: своя из снапшота, иначе встроенная «Формат»."""
    group = snapshot.get("group") or {}
    title = (group.get("title_i18n") or {}).get(locale, "").strip()
    return title or _FORMAT_LABEL.get(locale, _FORMAT_LABEL["en"])


def group_value_title(snapshot: dict, locale: str) -> str:
    value = snapshot.get("value") or {}
    titles = value.get("title_i18n") or {}
    return (titles.get(locale) or titles.get("en") or titles.get("ru") or "").strip()


def variant_parts(snapshot: dict, locale: str) -> list[str]:
    """Оси после количества человек — для строки-сводки в инвойсе."""
    parts = []

    duration = format_duration(snapshot.get("duration_minutes"), locale)
    if duration:
        parts.append(duration)

    value_title = group_value_title(snapshot, locale)
    if value_title:
        parts.append(value_title)

    return parts

"""Дописывает слаг города к слагам существующих впечатлений.

Новые впечатления получают слаг вида «rafting-in-mtkvari-tbilisi» прямо
в админке. Здесь тем же суффиксом дополняются уже заведённые: слаг не
пересобирается из названия, а лишь дополняется — так сохраняются слаги,
которые оператор правил вручную.

Обратная миграция срезает суффикс города (вместе с числовым хвостом
дедупликации). Слаги, обрезанные по лимиту 50 символов при накатке,
восстанавливаются до обрезанного вида — это осознанный компромисс.
"""
from __future__ import annotations

import re

from django.db import migrations

SLUG_MAX_LENGTH = 50


def _with_suffix(slug: str, suffix: str, taken: set[str]) -> str:
    """Слаг с суффиксом города, укладывающийся в 50 символов и не занятый."""
    tail = f"-{suffix}"
    candidate = slug[: max(SLUG_MAX_LENGTH - len(tail), 1)].rstrip("-") + tail
    number = 2
    while candidate in taken:
        tail = f"-{suffix}-{number}"
        candidate = slug[: max(SLUG_MAX_LENGTH - len(tail), 1)].rstrip("-") + tail
        number += 1
    return candidate


def add_city_suffix(apps, schema_editor):
    Experience = apps.get_model("catalog", "Experience")

    taken = set(Experience.objects.values_list("slug", flat=True))
    for experience in Experience.objects.select_related("city").exclude(city__isnull=True):
        suffix = (experience.city.slug or "").strip()
        if not suffix or experience.slug.endswith(f"-{suffix}") or experience.slug == suffix:
            continue

        new_slug = _with_suffix(experience.slug, suffix, taken)
        taken.discard(experience.slug)
        taken.add(new_slug)
        experience.slug = new_slug
        experience.save(update_fields=["slug"])


def strip_city_suffix(apps, schema_editor):
    Experience = apps.get_model("catalog", "Experience")

    taken = set(Experience.objects.values_list("slug", flat=True))
    for experience in Experience.objects.select_related("city").exclude(city__isnull=True):
        suffix = (experience.city.slug or "").strip()
        if not suffix:
            continue

        pattern = re.compile(rf"-{re.escape(suffix)}(-\d+)?$")
        new_slug = pattern.sub("", experience.slug)
        if new_slug == experience.slug or not new_slug or new_slug in taken:
            continue

        taken.discard(experience.slug)
        taken.add(new_slug)
        experience.slug = new_slug
        experience.save(update_fields=["slug"])


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0042_partner_city_alter_partner_email"),
    ]

    operations = [
        migrations.RunPython(add_city_suffix, strip_city_suffix),
    ]

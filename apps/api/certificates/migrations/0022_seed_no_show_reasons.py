"""Стартовый набор причин no-show.

Идемпотентно: повторный прогон обновит существующие записи (по `code`),
ничего не сломает. Если оператор после миграции добавит свои причины
через админку — их не тронем. Если оператор отредактировал заголовок
дефолтной причины (например, переформулировал), миграция вернёт его
к исходной версии — это сознательный компромисс ради идемпотентности.

Локализация лежит прямо в записях (`title_i18n` — JSONField), а не в
i18n JSON фронта: причина участвует и в админке оператора (Django), и
в форме партнёра (frontend) — централизовать удобнее в БД.
"""
from __future__ import annotations

from django.db import migrations


REASONS = [
    {
        "code": "client_no_show",
        "title_i18n": {
            "ru": "Клиент не пришёл",
            "en": "Client did not show up",
            "ka": "კლიენტი არ მოვიდა",
        },
        "requires_comment": False,
        "sort_order": 10,
    },
    {
        "code": "client_late",
        "title_i18n": {
            "ru": "Клиент опоздал и не был принят",
            "en": "Client was late and could not be served",
            "ka": "კლიენტი დააგვიანდა და ვერ მოვემსახურეთ",
        },
        "requires_comment": False,
        "sort_order": 20,
    },
    {
        "code": "client_refused_onsite",
        "title_i18n": {
            "ru": "Клиент отказался от услуги на месте",
            "en": "Client refused the service on site",
            "ka": "კლიენტმა ადგილზე უარი თქვა მომსახურებაზე",
        },
        "requires_comment": False,
        "sort_order": 30,
    },
    {
        "code": "other",
        "title_i18n": {
            "ru": "Другое",
            "en": "Other",
            "ka": "სხვა",
        },
        # Для «Другое» комментарий обязателен — иначе оператор не поймёт,
        # что именно произошло.
        "requires_comment": True,
        "sort_order": 100,
    },
]


def seed(apps, schema_editor):
    NoShowReason = apps.get_model("certificates", "NoShowReason")
    for entry in REASONS:
        NoShowReason.objects.update_or_create(
            code=entry["code"],
            defaults={
                "title_i18n": entry["title_i18n"],
                "requires_comment": entry["requires_comment"],
                "sort_order": entry["sort_order"],
                "is_active": True,
            },
        )


def unseed(apps, schema_editor):
    """Удаляет ровно те причины, которые мы сеяли (по `code`)."""
    NoShowReason = apps.get_model("certificates", "NoShowReason")
    codes = [entry["code"] for entry in REASONS]
    NoShowReason.objects.filter(code__in=codes).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0021_reseed_partner_agreement_email_templates"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]

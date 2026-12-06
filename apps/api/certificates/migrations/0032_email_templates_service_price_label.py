"""Заменяет подпись суммы «Номинал» → «Стоимость услуги» в письме получателю.

Единый термин experience-voucher: сумма сертификата — это стоимость одной
конкретной услуги, а не «номинал» денежного ваучера (B9). То же наименование
уже стоит на карточке сертификата, в PDF и в UI.

Меняет только те строки в `EmailTemplate`, которые точно совпадают с
предыдущим дефолтом (миграция `0018_email_templates_add_short_code`). Если
админ правил шаблон — не трогаем: замену подписи он сделает сам. Reversible.
"""

from __future__ import annotations

from django.db import migrations


# Тексты, заложенные в 0018 (текущий засеянный дефолт recipient_certificate).
# Совпадение = админ не трогал шаблон, можно безопасно обновить.
OLD_DEFAULTS: dict[str, dict[str, str]] = {
    "ru": {
        "subject": "Expera — ваш подарочный сертификат",
        "body": (
            "{greeting}"
            "Ваш подарочный сертификат Expera готов.\n"
            "\n"
            "{experience_line}"
            "Номер сертификата: {short_code}\n"
            "Номинал: {amount} ₾\n"
            "Действует с: {valid_from}\n"
            "Ссылка на сертификат: {url}\n"
            "{sender_message_block}"
        ),
    },
    "en": {
        "subject": "Expera — your gift certificate",
        "body": (
            "{greeting}"
            "Your Expera gift certificate is ready.\n"
            "\n"
            "{experience_line}"
            "Certificate number: {short_code}\n"
            "Amount: {amount} ₾\n"
            "Valid from: {valid_from}\n"
            "Certificate link: {url}\n"
            "{sender_message_block}"
        ),
    },
    "ka": {
        "subject": "Expera — თქვენი სასაჩუქრე სერტიფიკატი",
        "body": (
            "{greeting}"
            "თქვენი Expera-ს სასაჩუქრე სერტიფიკატი მზად არის.\n"
            "\n"
            "{experience_line}"
            "სერტიფიკატის ნომერი: {short_code}\n"
            "ნომინალი: {amount} ₾\n"
            "მოქმედებს: {valid_from}\n"
            "სერტიფიკატის ბმული: {url}\n"
            "{sender_message_block}"
        ),
    },
}


# Новый дефолт: «Номинал» → «Стоимость услуги» (та же строка, только подпись).
NEW_DEFAULTS: dict[str, dict[str, str]] = {
    "ru": {
        "subject": "Expera — ваш подарочный сертификат",
        "body": (
            "{greeting}"
            "Ваш подарочный сертификат Expera готов.\n"
            "\n"
            "{experience_line}"
            "Номер сертификата: {short_code}\n"
            "Стоимость услуги: {amount} ₾\n"
            "Действует с: {valid_from}\n"
            "Ссылка на сертификат: {url}\n"
            "{sender_message_block}"
        ),
    },
    "en": {
        "subject": "Expera — your gift certificate",
        "body": (
            "{greeting}"
            "Your Expera gift certificate is ready.\n"
            "\n"
            "{experience_line}"
            "Certificate number: {short_code}\n"
            "Service price: {amount} ₾\n"
            "Valid from: {valid_from}\n"
            "Certificate link: {url}\n"
            "{sender_message_block}"
        ),
    },
    "ka": {
        "subject": "Expera — თქვენი სასაჩუქრე სერტიფიკატი",
        "body": (
            "{greeting}"
            "თქვენი Expera-ს სასაჩუქრე სერტიფიკატი მზად არის.\n"
            "\n"
            "{experience_line}"
            "სერტიფიკატის ნომერი: {short_code}\n"
            "სერვისის ღირებულება: {amount} ₾\n"
            "მოქმედებს: {valid_from}\n"
            "სერტიფიკატის ბმული: {url}\n"
            "{sender_message_block}"
        ),
    },
}

KIND = "recipient_certificate"


def _upgrade(apps, schema_editor, from_map, to_map):
    EmailTemplate = apps.get_model("certificates", "EmailTemplate")
    for locale, old in from_map.items():
        new = to_map[locale]
        EmailTemplate.objects.filter(
            kind=KIND,
            locale=locale,
            subject=old["subject"],
            body=old["body"],
        ).update(subject=new["subject"], body=new["body"])


def forwards(apps, schema_editor):
    _upgrade(apps, schema_editor, OLD_DEFAULTS, NEW_DEFAULTS)


def backwards(apps, schema_editor):
    _upgrade(apps, schema_editor, NEW_DEFAULTS, OLD_DEFAULTS)


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0031_backfill_certificate_price_snapshots"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]

"""Добавляет строку «Действителен до: {expires_at}» в письмо получателю.

Письмо получателя обещало только дату начала действия («Действует с»), но не
срок истечения — хотя срок у сертификата есть и важен получателю. Добавляем
строку под valid_from.

Меняет только те строки в `EmailTemplate`, которые точно совпадают с текущим
дефолтом (после миграции `0032`). Если админ правил шаблон — не трогаем.
Reversible.
"""

from __future__ import annotations

from django.db import migrations


KIND = "recipient_certificate"

# Текущий засеянный дефолт (после 0032, «Стоимость услуги», без expires_at).
OLD_DEFAULTS: dict[str, str] = {
    "ru": (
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
    "en": (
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
    "ka": (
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
}

# Новый дефолт: + строка срока истечения под valid_from.
NEW_DEFAULTS: dict[str, str] = {
    "ru": (
        "{greeting}"
        "Ваш подарочный сертификат Expera готов.\n"
        "\n"
        "{experience_line}"
        "Номер сертификата: {short_code}\n"
        "Стоимость услуги: {amount} ₾\n"
        "Действует с: {valid_from}\n"
        "Действителен до: {expires_at}\n"
        "Ссылка на сертификат: {url}\n"
        "{sender_message_block}"
    ),
    "en": (
        "{greeting}"
        "Your Expera gift certificate is ready.\n"
        "\n"
        "{experience_line}"
        "Certificate number: {short_code}\n"
        "Service price: {amount} ₾\n"
        "Valid from: {valid_from}\n"
        "Valid until: {expires_at}\n"
        "Certificate link: {url}\n"
        "{sender_message_block}"
    ),
    "ka": (
        "{greeting}"
        "თქვენი Expera-ს სასაჩუქრე სერტიფიკატი მზად არის.\n"
        "\n"
        "{experience_line}"
        "სერტიფიკატის ნომერი: {short_code}\n"
        "სერვისის ღირებულება: {amount} ₾\n"
        "მოქმედებს: {valid_from}\n"
        "მოქმედების ვადა: {expires_at}\n"
        "სერტიფიკატის ბმული: {url}\n"
        "{sender_message_block}"
    ),
}


def _upgrade(apps, from_map, to_map):
    EmailTemplate = apps.get_model("certificates", "EmailTemplate")
    for locale, old in from_map.items():
        EmailTemplate.objects.filter(kind=KIND, locale=locale, body=old).update(
            body=to_map[locale]
        )


def forwards(apps, schema_editor):
    _upgrade(apps, OLD_DEFAULTS, NEW_DEFAULTS)


def backwards(apps, schema_editor):
    _upgrade(apps, NEW_DEFAULTS, OLD_DEFAULTS)


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0032_email_templates_service_price_label"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]

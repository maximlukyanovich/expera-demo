"""Заполняет `EmailTemplate` дефолтными значениями из `_EMAIL_DEFAULTS`.

Миграция идемпотентна: используем `get_or_create`, чтобы не перезатирать
правки, которые админ мог уже внести. На `reverse` удаляем только строки,
которые совпадают с дефолтом (чтобы не снести кастомные тексты).
"""

from __future__ import annotations

from django.db import migrations


# Локальная копия дефолтов, чтобы миграция не зависела от изменений в коде
# `certificates/tasks.py`. Если в `tasks.py` появятся новые виды/локали —
# следует добавить отдельную миграцию.
EMAIL_DEFAULTS: dict[str, dict[str, dict[str, str]]] = {
    "recipient_certificate": {
        "ru": {
            "subject": "Expera — ваш подарочный сертификат",
            "body": (
                "{greeting}"
                "Ваш подарочный сертификат Expera готов.\n"
                "\n"
                "{experience_line}"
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
                "ნომინალი: {amount} ₾\n"
                "მოქმედებს: {valid_from}\n"
                "სერტიფიკატის ბმული: {url}\n"
                "{sender_message_block}"
            ),
        },
    },
    "buyer_certificate": {
        "ru": {
            "subject": "Expera — покупка сертификата подтверждена",
            "body": (
                "Покупка подарочного сертификата Expera подтверждена.\n"
                "\n"
                "Получателю письмо будет отправлено: {valid_from}\n"
                "Ссылка на сертификат (будет доступна с начала действия): {url}\n"
                "\n"
                "В приложении: PDF-инвойс об оплате и копия сертификата.\n"
            ),
        },
        "en": {
            "subject": "Expera — certificate purchase confirmed",
            "body": (
                "Your Expera gift certificate purchase is confirmed.\n"
                "\n"
                "The recipient email will be sent on: {valid_from}\n"
                "Certificate link (available from the start time): {url}\n"
                "\n"
                "Attached: payment invoice PDF and a copy of the certificate.\n"
            ),
        },
        "ka": {
            "subject": "Expera — სერტიფიკატის შეძენა დადასტურდა",
            "body": (
                "Expera-ს სასაჩუქრე სერტიფიკატის შეძენა დადასტურდა.\n"
                "\n"
                "მიმღებს წერილი გაეგზავნება: {valid_from}\n"
                "სერტიფიკატის ბმული (ხელმისაწვდომი იქნება მოქმედების დაწყებიდან): {url}\n"
                "\n"
                "დანართში: გადახდის PDF-ინვოისი და სერტიფიკატის ასლი.\n"
            ),
        },
    },
}


def seed_defaults(apps, schema_editor):
    EmailTemplate = apps.get_model("certificates", "EmailTemplate")
    for kind, locales in EMAIL_DEFAULTS.items():
        for locale, payload in locales.items():
            EmailTemplate.objects.get_or_create(
                kind=kind,
                locale=locale,
                defaults={
                    "subject": payload["subject"],
                    "body": payload["body"],
                },
            )


def remove_unchanged_defaults(apps, schema_editor):
    """Удаляет только те строки, которые совпадают с дефолтом.

    Если админ поправил текст в админке — не трогаем.
    """
    EmailTemplate = apps.get_model("certificates", "EmailTemplate")
    for kind, locales in EMAIL_DEFAULTS.items():
        for locale, payload in locales.items():
            EmailTemplate.objects.filter(
                kind=kind,
                locale=locale,
                subject=payload["subject"],
                body=payload["body"],
            ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0016_emailtemplate"),
    ]

    operations = [
        migrations.RunPython(seed_defaults, remove_unchanged_defaults),
    ]

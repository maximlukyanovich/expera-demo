"""Добавляет строку «Номер сертификата: {short_code}» в шаблоны писем.

Меняет только те строки в `EmailTemplate`, которые точно совпадают с
предыдущим дефолтом (миграция `0017_seed_email_templates`). Если админ
правил шаблон — не трогаем: он сам решит, использовать ли новый
плейсхолдер `{short_code}`.
"""

from __future__ import annotations

from django.db import migrations


# Тексты, заложенные в 0017_seed_email_templates. Оставляем неизменными —
# если сравнение пройдёт, значит админ не трогал шаблон и его можно
# безопасно обновить до нового дефолта.
OLD_DEFAULTS: dict[str, dict[str, dict[str, str]]] = {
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


NEW_DEFAULTS: dict[str, dict[str, dict[str, str]]] = {
    "recipient_certificate": {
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
    },
    "buyer_certificate": {
        "ru": {
            "subject": "Expera — покупка сертификата подтверждена",
            "body": (
                "Покупка подарочного сертификата Expera подтверждена.\n"
                "\n"
                "Номер сертификата: {short_code}\n"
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
                "Certificate number: {short_code}\n"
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
                "სერტიფიკატის ნომერი: {short_code}\n"
                "მიმღებს წერილი გაეგზავნება: {valid_from}\n"
                "სერტიფიკატის ბმული (ხელმისაწვდომი იქნება მოქმედების დაწყებიდან): {url}\n"
                "\n"
                "დანართში: გადახდის PDF-ინვოისი და სერტიფიკატის ასლი.\n"
            ),
        },
    },
}


def _upgrade(apps, schema_editor, from_map, to_map):
    EmailTemplate = apps.get_model("certificates", "EmailTemplate")
    for kind, locales in from_map.items():
        for locale, old in locales.items():
            new = to_map[kind][locale]
            EmailTemplate.objects.filter(
                kind=kind,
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
        ("certificates", "0017_seed_email_templates"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]

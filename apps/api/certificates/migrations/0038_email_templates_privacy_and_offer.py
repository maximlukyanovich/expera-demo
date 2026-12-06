"""Письма: уведомление Получателю о данных + условия покупки Покупателю.

Юр-ревью, волна 3. Письмо Получателю дополняется плейсхолдером
`{privacy_notice_block}` — уведомлением об источнике данных (ст. 25 закона
«О защите персональных данных»: данные получены не от субъекта). Письмо
Покупателю — строкой об оферте (`{offer_terms_line}`) и условиями отказа со
ссылкой на форму возврата (`{refund_request_url}`) как подтверждением условий
на долговечном носителе.

Меняет только те строки в `EmailTemplate`, которые точно совпадают с текущим
дефолтом (recipient — после 0033, buyer — после 0017). Если админ правил
шаблон — не трогаем. Reversible.
"""

from __future__ import annotations

from django.db import migrations


# Текущие засеянные дефолты по (kind → locale → body).
OLD_DEFAULTS: dict[str, dict[str, str]] = {
    "recipient_certificate": {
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
    },
    "buyer_certificate": {
        "ru": (
            "Покупка подарочного сертификата Expera подтверждена.\n"
            "\n"
            "Номер сертификата: {short_code}\n"
            "Получателю письмо будет отправлено: {valid_from}\n"
            "Ссылка на сертификат (будет доступна с начала действия): {url}\n"
            "\n"
            "В приложении: PDF-инвойс об оплате и копия сертификата.\n"
        ),
        "en": (
            "Your Expera gift certificate purchase is confirmed.\n"
            "\n"
            "Certificate number: {short_code}\n"
            "The recipient email will be sent on: {valid_from}\n"
            "Certificate link (available from the start time): {url}\n"
            "\n"
            "Attached: payment invoice PDF and a copy of the certificate.\n"
        ),
        "ka": (
            "Expera-ს სასაჩუქრე სერტიფიკატის შეძენა დადასტურდა.\n"
            "\n"
            "სერტიფიკატის ნომერი: {short_code}\n"
            "მიმღებს წერილი გაეგზავნება: {valid_from}\n"
            "სერტიფიკატის ბმული (ხელმისაწვდომი იქნება მოქმედების დაწყებიდან): {url}\n"
            "\n"
            "დანართში: გადახდის PDF-ინვოისი და სერტიფიკატის ასლი.\n"
        ),
    },
}

# Новые дефолты: recipient + {privacy_notice_block}; buyer + оферта и отказ.
NEW_DEFAULTS: dict[str, dict[str, str]] = {
    "recipient_certificate": {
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
            "{privacy_notice_block}"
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
            "{privacy_notice_block}"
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
            "{privacy_notice_block}"
        ),
    },
    "buyer_certificate": {
        "ru": (
            "Покупка подарочного сертификата Expera подтверждена.\n"
            "\n"
            "Номер сертификата: {short_code}\n"
            "Получателю письмо будет отправлено: {valid_from}\n"
            "Ссылка на сертификат (будет доступна с начала действия): {url}\n"
            "\n"
            "{offer_terms_line}"
            "Право отказа: до активации сертификата — в течение всего срока его "
            "действия и 30 дней после истечения; после активации, но до оказания "
            "услуги — в течение 14 календарных дней с даты покупки. "
            "Запросить возврат: {refund_request_url}\n"
            "\n"
            "В приложении: PDF-инвойс об оплате и копия сертификата.\n"
        ),
        "en": (
            "Your Expera gift certificate purchase is confirmed.\n"
            "\n"
            "Certificate number: {short_code}\n"
            "The recipient email will be sent on: {valid_from}\n"
            "Certificate link (available from the start time): {url}\n"
            "\n"
            "{offer_terms_line}"
            "Right of withdrawal: before the certificate is activated — during its "
            "entire validity period and for 30 days after expiry; after activation "
            "but before the service is provided — within 14 calendar days from the "
            "purchase date. To request a refund: {refund_request_url}\n"
            "\n"
            "Attached: payment invoice PDF and a copy of the certificate.\n"
        ),
        "ka": (
            "Expera-ს სასაჩუქრე სერტიფიკატის შეძენა დადასტურდა.\n"
            "\n"
            "სერტიფიკატის ნომერი: {short_code}\n"
            "მიმღებს წერილი გაეგზავნება: {valid_from}\n"
            "სერტიფიკატის ბმული (ხელმისაწვდომი იქნება მოქმედების დაწყებიდან): {url}\n"
            "\n"
            "{offer_terms_line}"
            "უარის თქმის უფლება: სერტიფიკატის აქტივაციამდე — მოქმედების მთელი ვადის "
            "განმავლობაში და ვადის გასვლიდან 30 დღის განმავლობაში; აქტივაციის შემდეგ, "
            "მაგრამ მომსახურების გაწევამდე — შეძენიდან 14 კალენდარული დღის "
            "განმავლობაში. თანხის დაბრუნების მოთხოვნა: {refund_request_url}\n"
            "\n"
            "დანართში: გადახდის PDF-ინვოისი და სერტიფიკატის ასლი.\n"
        ),
    },
}


def _upgrade(apps, from_map, to_map):
    EmailTemplate = apps.get_model("certificates", "EmailTemplate")
    for kind, locales in from_map.items():
        for locale, old in locales.items():
            EmailTemplate.objects.filter(kind=kind, locale=locale, body=old).update(
                body=to_map[kind][locale]
            )


def forwards(apps, schema_editor):
    _upgrade(apps, OLD_DEFAULTS, NEW_DEFAULTS)


def backwards(apps, schema_editor):
    _upgrade(apps, NEW_DEFAULTS, OLD_DEFAULTS)


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0037_backfill_activation_variant_snapshots"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]

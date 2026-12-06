"""Письмо Покупателю: плейсхолдер `{early_performance_line}`.

Юр-ревью, волна 3. Если Покупатель дал на чекауте согласие на раннее оказание
услуги (до истечения 14-дневного срока отказа), письмо-подтверждение фиксирует
это на «долговечном носителе». Без согласия строка схлопывается в пусто.

Меняет только те строки в `EmailTemplate`, которые точно совпадают с дефолтом
после 0038. Если админ правил шаблон — не трогаем. Reversible.
"""

from __future__ import annotations

from django.db import migrations


KIND = "buyer_certificate"

# Дефолт после 0038 (строка права отказа без early_performance_line).
OLD_DEFAULTS: dict[str, str] = {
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
}

# Новый дефолт: + {early_performance_line} после строки права отказа.
NEW_DEFAULTS: dict[str, str] = {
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
        "{early_performance_line}"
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
        "{early_performance_line}"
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
        "{early_performance_line}"
        "\n"
        "დანართში: გადახდის PDF-ინვოისი და სერტიფიკატის ასლი.\n"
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
        ("certificates", "0039_certificate_partner_tax_id"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]

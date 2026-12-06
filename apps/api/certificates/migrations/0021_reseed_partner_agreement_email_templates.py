"""Перезаписывает email-шаблоны 'partner_agreement_signed' с новыми плейсхолдерами.

Заменяет {operator_name} на раздельные {operator_legal_name} и {platform_name},
которые вводятся миграцией 0006 в приложении `agreements`.
"""
from django.db import migrations


_TEMPLATES = [
    {
        "kind": "partner_agreement_signed",
        "locale": "en",
        "subject": "Your signed partnership agreement — {platform_name}",
        "body": (
            "Hello {name},\n"
            "\n"
            "Please find attached your signed partnership agreement with {platform_name}.\n"
            "Signed on: {date}\n"
            "Operator: {operator_legal_name}\n"
            "\n"
            "If you have any questions, contact us: partners@expera.ge.\n"
            "\n"
            "Best regards,\n"
            "{platform_name} Team"
        ),
    },
    {
        "kind": "partner_agreement_signed",
        "locale": "ru",
        "subject": "Подписанный договор о сотрудничестве — {platform_name}",
        "body": (
            "Здравствуйте, {name}!\n"
            "\n"
            "Во вложении — подписанный договор о сотрудничестве с платформой {platform_name}.\n"
            "Дата подписания: {date}\n"
            "Со стороны платформы: {operator_legal_name}\n"
            "\n"
            "Если у вас будут вопросы, напишите нам: partners@expera.ge.\n"
            "\n"
            "С уважением,\n"
            "Команда {platform_name}"
        ),
    },
    {
        "kind": "partner_agreement_signed",
        "locale": "ka",
        "subject": "ხელმოწერილი პარტნიორული ხელშეკრულება — {platform_name}",
        "body": (
            "გამარჯობა, {name}!\n"
            "\n"
            "დანართში — {platform_name}-სთან ხელმოწერილი პარტნიორული ხელშეკრულება.\n"
            "ხელმოწერის თარიღი: {date}\n"
            "პლატფორმის მხრიდან: {operator_legal_name}\n"
            "\n"
            "კითხვების შემთხვევაში დაგვიკავშირდით: partners@expera.ge.\n"
            "\n"
            "პატივისცემით,\n"
            "{platform_name}-ს გუნდი"
        ),
    },
]


def reseed(apps, schema_editor):
    EmailTemplate = apps.get_model("certificates", "EmailTemplate")
    for tpl in _TEMPLATES:
        EmailTemplate.objects.update_or_create(
            kind=tpl["kind"],
            locale=tpl["locale"],
            defaults={"subject": tpl["subject"], "body": tpl["body"]},
        )


def noop_reverse(apps, schema_editor):
    # При откате остаётся версия 0020. Возврат не делаем.
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("certificates", "0020_seed_partner_agreement_email_templates"),
        ("agreements", "0006_split_operator_and_platform_name"),
    ]

    operations = [
        migrations.RunPython(reseed, reverse_code=noop_reverse),
    ]

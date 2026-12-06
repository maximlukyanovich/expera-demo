"""Сидинг email-шаблонов для отправки подписанного партнёрского договора.

Шаблоны редактируются в Django admin (модель `EmailTemplate`).
Поддерживаемые плейсхолдеры: {name}, {company}, {date}, {operator_name}.

Если запись отсутствует или поле пустое — задействуется hardcoded-дефолт
из `agreements/tasks.py::_AGREEMENT_EMAIL_DEFAULTS` (та же семантика,
что и у сертификатных писем).
"""
from django.db import migrations


_TEMPLATES = [
    {
        "kind": "partner_agreement_signed",
        "locale": "en",
        "subject": "Your signed partnership agreement — Expera",
        "body": (
            "Hello {name},\n"
            "\n"
            "Please find attached your signed partnership agreement with Expera.\n"
            "Signed on: {date}\n"
            "Operator: {operator_name}\n"
            "\n"
            "If you have any questions, contact us: partners@expera.ge.\n"
            "\n"
            "Best regards,\n"
            "Expera Team"
        ),
    },
    {
        "kind": "partner_agreement_signed",
        "locale": "ru",
        "subject": "Подписанный договор о сотрудничестве — Expera",
        "body": (
            "Здравствуйте, {name}!\n"
            "\n"
            "Во вложении — подписанный договор о сотрудничестве с платформой Expera.\n"
            "Дата подписания: {date}\n"
            "Со стороны платформы: {operator_name}\n"
            "\n"
            "Если у вас будут вопросы, напишите нам: partners@expera.ge.\n"
            "\n"
            "С уважением,\n"
            "Команда Expera"
        ),
    },
    {
        "kind": "partner_agreement_signed",
        "locale": "ka",
        "subject": "ხელმოწერილი პარტნიორული ხელშეკრულება — Expera",
        "body": (
            "გამარჯობა, {name}!\n"
            "\n"
            "დანართში — Expera-სთან ხელმოწერილი პარტნიორული ხელშეკრულება.\n"
            "ხელმოწერის თარიღი: {date}\n"
            "პლატფორმის მხრიდან: {operator_name}\n"
            "\n"
            "კითხვების შემთხვევაში დაგვიკავშირდით: partners@expera.ge.\n"
            "\n"
            "პატივისცემით,\n"
            "Expera-ს გუნდი"
        ),
    },
]


def seed_email_templates(apps, schema_editor):
    EmailTemplate = apps.get_model("certificates", "EmailTemplate")
    for tpl in _TEMPLATES:
        EmailTemplate.objects.update_or_create(
            kind=tpl["kind"],
            locale=tpl["locale"],
            defaults={"subject": tpl["subject"], "body": tpl["body"]},
        )


def remove_email_templates(apps, schema_editor):
    EmailTemplate = apps.get_model("certificates", "EmailTemplate")
    EmailTemplate.objects.filter(kind="partner_agreement_signed").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("certificates", "0019_alter_emailtemplate_kind"),
    ]

    operations = [
        migrations.RunPython(seed_email_templates, reverse_code=remove_email_templates),
    ]

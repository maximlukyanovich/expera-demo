from django.db import migrations

# Сид редактируемых через admin шаблонов письма-напоминания о скором истечении
# срока действия сертификата. Тексты совпадают с hardcoded-дефолтами в
# certificates/tasks.py::_EMAIL_DEFAULTS["pre_expiry_certificate"] (fallback).
_KIND = "pre_expiry_certificate"

_TEMPLATES = [
    {
        "locale": "ru",
        "subject": "Ваш сертификат Expera скоро истекает",
        "body": (
            "{greeting}"
            "Напоминаем, что срок действия вашего сертификата Expera скоро истекает.\n"
            "\n"
            "Сертификат: {short_code}\n"
            "Услуга: {experience_title}\n"
            "Партнёр: {partner_name}\n"
            "Действителен до: {expires_at}\n"
            "\n"
            "Чтобы воспользоваться сертификатом, откройте его страницу и активируйте "
            "до окончания срока действия:\n"
            "\n"
            "{url}\n"
            "\n"
            "После активации вы получите контакты партнёра и сможете согласовать "
            "удобную дату оказания услуги.\n"
            "\n"
            "Актуальная информация о сертификате, сроке действия и правилах использования "
            "доступна на странице сертификата.\n"
            "\n"
            "Если у вас возникли вопросы, напишите нам: {support_email}\n"
            "\n"
            "Expera\n"
        ),
    },
    {
        "locale": "en",
        "subject": "Your Expera voucher expires soon",
        "body": (
            "{greeting}"
            "This is a reminder that your Expera voucher will expire soon.\n"
            "\n"
            "Voucher: {short_code}\n"
            "Experience: {experience_title}\n"
            "Partner: {partner_name}\n"
            "Valid until: {expires_at}\n"
            "\n"
            "To use your voucher, please open the voucher page and activate it before "
            "the expiry date:\n"
            "\n"
            "{url}\n"
            "\n"
            "After activation, you will receive the partner's contact details and will be "
            "able to arrange a convenient date for the service.\n"
            "\n"
            "The current voucher details, validity period and usage rules are available "
            "on the voucher page.\n"
            "\n"
            "If you have any questions, contact us at: {support_email}\n"
            "\n"
            "Expera\n"
        ),
    },
    {
        "locale": "ka",
        "subject": "თქვენი Expera-ს ვაუჩერის ვადა მალე იწურება",
        "body": (
            "{greeting}"
            "შეგახსენებთ, რომ თქვენი Expera-ს ვაუჩერის მოქმედების ვადა მალე იწურება.\n"
            "\n"
            "ვაუჩერი: {short_code}\n"
            "სერვისი: {experience_title}\n"
            "პარტნიორი: {partner_name}\n"
            "მოქმედებს: {expires_at}-მდე\n"
            "\n"
            "ვაუჩერით სარგებლობისთვის გახსენით მისი გვერდი და გააქტიურეთ "
            "ვადის ამოწურვამდე:\n"
            "\n"
            "{url}\n"
            "\n"
            "აქტივაციის შემდეგ მიიღებთ პარტნიორის საკონტაქტო მონაცემებს და შეძლებთ "
            "მოსახერხებელი თარიღის შეთანხმებას.\n"
            "\n"
            "სერტიფიკატის მიმდინარე დეტალები, მოქმედების ვადა და გამოყენების წესები "
            "ხელმისაწვდომია სერტიფიკატის გვერდზე.\n"
            "\n"
            "კითხვების შემთხვევაში მოგვწერეთ: {support_email}\n"
            "\n"
            "Expera\n"
        ),
    },
]


def seed_pre_expiry_templates(apps, schema_editor):
    EmailTemplate = apps.get_model("certificates", "EmailTemplate")
    for tpl in _TEMPLATES:
        EmailTemplate.objects.update_or_create(
            kind=_KIND,
            locale=tpl["locale"],
            defaults={"subject": tpl["subject"], "body": tpl["body"]},
        )


def remove_pre_expiry_templates(apps, schema_editor):
    EmailTemplate = apps.get_model("certificates", "EmailTemplate")
    EmailTemplate.objects.filter(kind=_KIND).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0027_certificate_pre_expiry_email_sent_at"),
    ]

    operations = [
        migrations.RunPython(seed_pre_expiry_templates, reverse_code=remove_pre_expiry_templates),
    ]

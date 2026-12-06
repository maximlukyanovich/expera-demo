import pytest
from django.core import mail
from django.urls import reverse

from certificates.models import EmailTemplate, EmailTemplateKind, EmailTemplateLocale


def _use_plain_static(settings):
    # В тестах нет собранного манифеста статики (ManifestStaticFilesStorage),
    # поэтому рендер admin-шаблона падал бы на {% static %}. Переключаем на
    # простое хранилище, чтобы проверить именно контент письма.
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }


@pytest.mark.django_db
def test_preview_renders_sample_data(admin_client, settings):
    _use_plain_static(settings)
    template = EmailTemplate.objects.update_or_create(
        kind=EmailTemplateKind.PRE_EXPIRY_CERTIFICATE,
        locale=EmailTemplateLocale.RU,
        defaults={"subject": "Скоро истекает {short_code}", "body": "{greeting}Партнёр: {partner_name}\nСсылка: {url}"},
    )[0]

    url = reverse("admin:certificates_emailtemplate_preview", args=[template.pk])
    response = admin_client.get(url)

    assert response.status_code == 200
    content = response.content.decode()
    # Плейсхолдеры подставлены примерными данными.
    assert "EX-276165" in content
    assert "Acme Spa" in content
    assert "https://expera.ge" in content


@pytest.mark.django_db
def test_preview_works_for_agreement_kind(admin_client, settings):
    _use_plain_static(settings)
    # partner_agreement_signed рендерится другим кодом (_render_agreement_email).
    template = EmailTemplate.objects.update_or_create(
        kind=EmailTemplateKind.PARTNER_AGREEMENT_SIGNED,
        locale=EmailTemplateLocale.RU,
        defaults={"subject": "Договор {platform_name}", "body": "Здравствуйте, {name}! Со стороны платформы: {operator_legal_name}"},
    )[0]

    url = reverse("admin:certificates_emailtemplate_preview", args=[template.pk])
    response = admin_client.get(url)

    assert response.status_code == 200
    content = response.content.decode()
    assert "Expera" in content
    assert "Anna" in content


@pytest.mark.django_db
def test_send_test_delivers_email(admin_client, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DEFAULT_FROM_EMAIL = "noreply@expera.ge"

    template = EmailTemplate.objects.update_or_create(
        kind=EmailTemplateKind.RECIPIENT_CERTIFICATE,
        locale=EmailTemplateLocale.RU,
        defaults={"subject": "Ваш сертификат {short_code}", "body": "{greeting}Ссылка: {url}"},
    )[0]

    url = reverse("admin:certificates_emailtemplate_send_test", args=[template.pk])
    response = admin_client.post(url, {"to": "operator@example.com"})

    assert response.status_code == 302
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == ["operator@example.com"]
    assert message.subject.startswith("[ТЕСТ]")
    assert "EX-276165" in message.subject
    assert message.attachments == []


@pytest.mark.django_db
def test_send_test_get_redirects_without_sending(admin_client):
    template = EmailTemplate.objects.update_or_create(
        kind=EmailTemplateKind.BUYER_CERTIFICATE,
        locale=EmailTemplateLocale.RU,
        defaults={"subject": "s", "body": "b"},
    )[0]

    url = reverse("admin:certificates_emailtemplate_send_test", args=[template.pk])
    response = admin_client.get(url)

    assert response.status_code == 302
    assert mail.outbox == []

import pytest

from certificates.models import EmailTemplate, EmailTemplateKind, EmailTemplateLocale
from certificates.tasks import (
    _EMAIL_DEFAULTS,
    build_pre_expiry_email_context,
    render_email_template,
)


def _ctx(**overrides):
    base = {
        "greeting": "",
        "experience_line": "",
        "experience_title": "Spa day",
        "short_code": "EX-123456",
        "amount": "300",
        "valid_from": "2026-05-01 12:00",
        "url": "https://expera.ge/ru/certificates/abc",
        "sender_message_block": "",
        "invoice_note": "",
    }
    base.update(overrides)
    return base


@pytest.mark.django_db
def test_render_returns_defaults_when_no_override():
    rendered = render_email_template(
        kind="recipient_certificate",
        locale="ru",
        context=_ctx(),
    )
    assert rendered["subject"] == _EMAIL_DEFAULTS["recipient_certificate"]["ru"]["subject"]
    assert "Ваш подарочный сертификат Expera готов" in rendered["body"]
    assert "Номер сертификата: EX-123456" in rendered["body"]
    assert "300 ₾" in rendered["body"]
    assert "https://expera.ge/ru/certificates/abc" in rendered["body"]


@pytest.mark.django_db
def test_render_uses_admin_override_for_matching_locale():
    EmailTemplate.objects.update_or_create(
        kind=EmailTemplateKind.RECIPIENT_CERTIFICATE,
        locale=EmailTemplateLocale.RU,
        defaults={
            "subject": "Кастомная тема {experience_title}",
            "body": "Кастомное тело для {experience_title} — {url}",
        },
    )

    ru = render_email_template(
        kind="recipient_certificate",
        locale="ru",
        context=_ctx(experience_title="Прыжок"),
    )
    en = render_email_template(
        kind="recipient_certificate",
        locale="en",
        context=_ctx(),
    )

    assert ru["subject"] == "Кастомная тема Прыжок"
    assert ru["body"] == "Кастомное тело для Прыжок — https://expera.ge/ru/certificates/abc"
    # Другая локаль не затронута.
    assert en["subject"] == _EMAIL_DEFAULTS["recipient_certificate"]["en"]["subject"]


@pytest.mark.django_db
def test_empty_override_falls_back_to_default():
    EmailTemplate.objects.update_or_create(
        kind=EmailTemplateKind.BUYER_CERTIFICATE,
        locale=EmailTemplateLocale.EN,
        defaults={"subject": "   ", "body": "   "},
    )
    en = render_email_template(
        kind="buyer_certificate",
        locale="en",
        context=_ctx(),
    )
    assert en["subject"] == _EMAIL_DEFAULTS["buyer_certificate"]["en"]["subject"]
    assert "Attached" in en["body"]


@pytest.mark.django_db
def test_missing_placeholder_in_admin_template_does_not_crash():
    # В админском шаблоне используется плейсхолдер, которого нет в контексте.
    EmailTemplate.objects.update_or_create(
        kind=EmailTemplateKind.BUYER_CERTIFICATE,
        locale=EmailTemplateLocale.RU,
        defaults={
            "subject": "Тема: {nonexistent_key}",
            "body": "Тело: {nonexistent_key} и {url}",
        },
    )
    ru = render_email_template(
        kind="buyer_certificate",
        locale="ru",
        context=_ctx(),
    )
    # Отсутствующий ключ тихо заменяется пустой строкой.
    assert ru["subject"] == "Тема: "
    assert ru["body"] == "Тело:  и https://expera.ge/ru/certificates/abc"


@pytest.mark.django_db
def test_unknown_locale_falls_back_to_ru_defaults():
    rendered = render_email_template(
        kind="recipient_certificate",
        locale="zz",
        context=_ctx(),
    )
    assert rendered["subject"] == _EMAIL_DEFAULTS["recipient_certificate"]["ru"]["subject"]


# --- Pre-expiry email (напоминание о скором истечении) ---------------------------------


def _pre_expiry_ctx(**overrides):
    base = {
        "greeting": "",
        "short_code": "EX-654321",
        "experience_title": "Spa day",
        "partner_name": "Acme Spa",
        "expires_at": "2026-06-01 12:00",
        "url": "https://expera.ge/ru/certificates/xyz",
        "support_email": "support@expera.ge",
    }
    base.update(overrides)
    return base


@pytest.mark.django_db
def test_render_pre_expiry_uses_defaults():
    rendered = render_email_template(
        kind="pre_expiry_certificate",
        locale="ru",
        context=_pre_expiry_ctx(),
    )
    assert rendered["subject"] == _EMAIL_DEFAULTS["pre_expiry_certificate"]["ru"]["subject"]
    assert "скоро истекает" in rendered["body"]
    assert "Сертификат: EX-654321" in rendered["body"]
    assert "Партнёр: Acme Spa" in rendered["body"]
    assert "Действителен до: 2026-06-01 12:00" in rendered["body"]
    assert "https://expera.ge/ru/certificates/xyz" in rendered["body"]
    assert "support@expera.ge" in rendered["body"]


@pytest.mark.django_db
def test_build_pre_expiry_email_context_from_certificate(settings):
    from datetime import timedelta
    from decimal import Decimal

    from django.utils import timezone

    from catalog.models import City, Experience, Partner
    from certificates.models import Certificate

    settings.SUPPORT_EMAIL = "help@expera.ge"

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    partner = Partner.objects.create(name="Acme Spa", email="p@example.com")
    exp = Experience.objects.create(
        slug="pre-exp",
        title="Spa day",
        city=city,
        price_gel=Decimal("150.00"),
        is_active=True,
        is_approved=True,
        partner=partner,
    )
    cert = Certificate.objects.create(
        initial_amount_gel=Decimal("150.00"),
        balance_gel=Decimal("150.00"),
        expires_at=timezone.now() + timedelta(days=10),
        gifted_experience=exp,
        selected_experience=exp,
        recipient_name="Аня",
        locale="ru",
    )

    ctx = build_pre_expiry_email_context(certificate=cert, locale="ru")
    assert ctx["partner_name"] == "Acme Spa"
    assert ctx["short_code"] == cert.short_code
    assert ctx["experience_title"] == "Spa day"
    assert ctx["support_email"] == "help@expera.ge"
    assert str(cert.public_id) in ctx["url"]
    assert ctx["greeting"].startswith("Здравствуйте, Аня")
    assert ctx["expires_at"]

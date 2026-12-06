from datetime import timedelta
from decimal import Decimal

import pytest
from django.core import mail
from django.utils import timezone

from catalog.models import City, Experience
from certificates.models import Certificate
from certificates.tasks import send_certificate_copy_to_buyer


@pytest.mark.django_db
def test_send_certificate_copy_to_buyer_attaches_certificate_and_invoice(monkeypatch, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DEFAULT_FROM_EMAIL = "noreply@expera.ge"

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-buyer-email",
        title="SPA Buyer Email",
        city=city,
        price_gel=Decimal("200.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=experience.price_gel,
        balance_gel=experience.price_gel,
        gifted_experience=experience,
        selected_experience=experience,
        valid_from=timezone.now() - timedelta(minutes=1),
        expires_at=timezone.now() + timedelta(days=365),
        locale="ru",
        buyer_email="buyer@example.com",
        gifted_experience_title_i18n={"ru": "SPA", "en": "SPA", "ka": "SPA"},
        gifted_experience_short_description_i18n={"ru": "Desc", "en": "Desc", "ka": "Desc"},
        gifted_experience_cover_image_url="",
    )

    # Подменяем тяжёлые PDF-рендеры, чтобы тест не зависел от WeasyPrint.
    monkeypatch.setattr(
        "certificates.tasks.get_or_create_email_pdf_artifact",
        lambda **kwargs: b"%PDF-fake-certificate",
    )
    monkeypatch.setattr(
        "certificates.tasks.get_or_create_buyer_invoice_pdf",
        lambda **kwargs: b"%PDF-fake-invoice",
    )

    send_certificate_copy_to_buyer.run(str(certificate.id), "ru")

    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == ["buyer@example.com"]
    assert len(message.attachments) == 2

    filenames = [att[0] for att in message.attachments]
    assert any("expera-certificate-" in name for name in filenames)
    assert any("expera-invoice-" in name for name in filenames)

    # В теле упоминаем вложения
    assert "инвойс" in message.body.lower() or "invoice" in message.body.lower()

    certificate.refresh_from_db()
    assert certificate.buyer_email_sent_at is not None
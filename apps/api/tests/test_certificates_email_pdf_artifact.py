from datetime import timedelta
from decimal import Decimal
import io

import pytest
from django.utils import timezone

from catalog.models import City, Experience
from certificates.models import Certificate
from certificates.tasks import (
    get_or_create_buyer_invoice_pdf,
    get_or_create_email_pdf_artifact,
)


class FakeStorage:
    def __init__(self):
        self.files: dict[str, bytes] = {}
        self.modified: dict[str, timezone.datetime] = {}

    def exists(self, name: str) -> bool:
        return name in self.files

    def get_modified_time(self, name: str):
        return self.modified[name]

    def delete(self, name: str) -> None:
        self.files.pop(name, None)
        self.modified.pop(name, None)

    def open(self, name: str, mode: str = "rb"):
        return io.BytesIO(self.files[name])

    def save(self, name: str, content):
        self.files[name] = content.read()
        self.modified[name] = timezone.now()
        return name


@pytest.mark.django_db
def test_email_pdf_artifact_reused_for_retries(monkeypatch):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-email-artifact",
        title="SPA Email Artifact",
        city=city,
        price_gel=Decimal("100.00"),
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
        gifted_experience_title_i18n={"ru": "SPA", "en": "SPA", "ka": "SPA"},
        gifted_experience_short_description_i18n={"ru": "Desc", "en": "Desc", "ka": "Desc"},
        gifted_experience_cover_image_url="",
    )

    calls = {"count": 0}

    def fake_render_certificate_pdf(*, certificate, locale, base_url=None):
        calls["count"] += 1
        return b"%PDF-fake-email-artifact"

    monkeypatch.setattr("certificates.pdf.render_certificate_pdf", fake_render_certificate_pdf)
    monkeypatch.setattr("certificates.tasks.default_storage", FakeStorage())

    first = get_or_create_email_pdf_artifact(
        certificate=certificate,
        locale="ru",
        purpose="recipient_email_attachment",
    )
    second = get_or_create_email_pdf_artifact(
        certificate=certificate,
        locale="ru",
        purpose="recipient_email_attachment",
    )

    assert first == b"%PDF-fake-email-artifact"
    assert second == b"%PDF-fake-email-artifact"
    assert calls["count"] == 1


@pytest.mark.django_db
def test_buyer_invoice_pdf_artifact_reused_for_retries(monkeypatch):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-invoice-artifact",
        title="SPA Invoice Artifact",
        city=city,
        price_gel=Decimal("150.00"),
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

    calls = {"count": 0}

    def fake_render_invoice(*, certificate, locale, base_url=None):
        calls["count"] += 1
        return b"%PDF-fake-invoice"

    monkeypatch.setattr("certificates.invoice.render_purchase_invoice_pdf", fake_render_invoice)
    monkeypatch.setattr("certificates.tasks.default_storage", FakeStorage())

    first = get_or_create_buyer_invoice_pdf(certificate=certificate, locale="ru")
    second = get_or_create_buyer_invoice_pdf(certificate=certificate, locale="ru")

    assert first == b"%PDF-fake-invoice"
    assert second == b"%PDF-fake-invoice"
    assert calls["count"] == 1

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core import mail
from django.utils import timezone

from catalog.models import City, Experience, Partner
from certificates.models import (
    Certificate,
    CertificateActivation,
    CertificateActivationStatus,
    PartnerPayoutStatus,
)
from certificates.tasks import notify_ops_activation_event, notify_ops_certificate_purchased


def _make_certificate(experience, **overrides):
    defaults = dict(
        initial_amount_gel=experience.price_gel,
        balance_gel=experience.price_gel,
        gifted_experience=experience,
        selected_experience=experience,
        valid_from=timezone.now() - timedelta(minutes=1),
        expires_at=timezone.now() + timedelta(days=365),
        locale="ru",
        buyer_email="buyer@example.com",
        recipient_email="recipient@example.com",
    )
    defaults.update(overrides)
    return Certificate.objects.create(**defaults)


@pytest.mark.django_db
def test_notify_ops_certificate_purchased_builds_email(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.OPS_NOTIFY_TO = ["ops@expera.ge"]

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-ops-purchase",
        title="SPA Ops",
        city=city,
        price_gel=Decimal("200.00"),
        is_active=True,
    )
    certificate = _make_certificate(experience)

    notify_ops_certificate_purchased.run(str(certificate.id), "ru")

    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == ["ops@expera.ge"]
    assert certificate.short_code in message.subject
    assert "SPA Ops" in message.body
    assert "buyer@example.com" in message.body
    assert "recipient@example.com" in message.body
    assert "200.00" in message.body


@pytest.mark.django_db
def test_notify_ops_redeemed_includes_partner_payout_block(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.OPS_NOTIFY_TO = ["ops@expera.ge"]

    city, _ = City.objects.get_or_create(slug="batumi", defaults={"title": "Batumi"})
    partner = Partner.objects.create(
        name="Adventure LLC",
        email="partner@example.com",
        account_number="GE00TB1234567890",
        commission_rate="15",
    )
    experience = Experience.objects.create(
        slug="jetski-ops-redeem",
        title="Jet Ski Ops",
        city=city,
        price_gel=Decimal("120.00"),
        is_active=True,
        partner=partner,
    )
    certificate = _make_certificate(experience, initial_amount_gel=Decimal("300.00"), balance_gel=Decimal("180.00"))
    activation = CertificateActivation.objects.create(
        certificate=certificate,
        experience=experience,
        locked_price_gel=Decimal("120.00"),
        status=CertificateActivationStatus.REDEEMED,
        partner_payout_status=PartnerPayoutStatus.DUE,
    )

    notify_ops_activation_event.run(str(activation.id), "redeemed")

    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == ["ops@expera.ge"]
    assert "Услуга оказана" in message.subject
    assert certificate.short_code in message.subject
    # Блок выплаты партнёру с реквизитами
    assert "Adventure LLC" in message.body
    assert "GE00TB1234567890" in message.body
    assert "15%" in message.body
    assert "120.00" in message.body


@pytest.mark.django_db
def test_notify_ops_skipped_when_recipients_empty(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.OPS_NOTIFY_TO = []

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-ops-empty",
        title="SPA Empty",
        city=city,
        price_gel=Decimal("200.00"),
        is_active=True,
    )
    certificate = _make_certificate(experience)

    notify_ops_certificate_purchased.run(str(certificate.id), "ru")

    assert len(mail.outbox) == 0

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core import mail
from django.utils import timezone

from catalog.models import City, Experience, Partner
from certificates.models import Certificate
from certificates.tasks import (
    send_pre_expiry_certificate_to_recipient,
    send_pre_expiry_certificates,
)


def _experience(slug="pre-expiry-exp"):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    partner = Partner.objects.create(name="Acme Spa", email="partner@example.com")
    return Experience.objects.create(
        slug=slug,
        title="Spa day",
        city=city,
        price_gel=Decimal("150.00"),
        is_active=True,
        is_approved=True,
        partner=partner,
    )


def _certificate(experience, *, days_to_expiry=10, **overrides):
    defaults = dict(
        initial_amount_gel=Decimal("150.00"),
        balance_gel=Decimal("150.00"),
        gifted_experience=experience,
        selected_experience=experience,
        valid_from=timezone.now() - timedelta(days=1),
        expires_at=timezone.now() + timedelta(days=days_to_expiry),
        locale="ru",
        recipient_name="Аня",
        recipient_email="recipient@example.com",
        buyer_email="buyer@example.com",
    )
    defaults.update(overrides)
    return Certificate.objects.create(**defaults)


@pytest.mark.django_db
def test_worker_sends_to_recipient_and_stamps(settings):
    settings.CERTIFICATE_PRE_EXPIRY_ENABLED = True
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DEFAULT_FROM_EMAIL = "noreply@expera.ge"

    cert = _certificate(_experience())

    send_pre_expiry_certificate_to_recipient.run(str(cert.id), "ru")

    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    # Письмо — только Получателю, без вложений.
    assert message.to == ["recipient@example.com"]
    assert message.attachments == []
    assert "скоро истекает" in message.body
    assert "Acme Spa" in message.body

    cert.refresh_from_db()
    assert cert.pre_expiry_email_sent_at is not None


@pytest.mark.django_db
def test_worker_noop_when_disabled(settings):
    settings.CERTIFICATE_PRE_EXPIRY_ENABLED = False
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

    cert = _certificate(_experience())

    send_pre_expiry_certificate_to_recipient.run(str(cert.id), "ru")

    assert mail.outbox == []
    cert.refresh_from_db()
    assert cert.pre_expiry_email_sent_at is None


@pytest.mark.django_db
def test_worker_is_idempotent(settings):
    settings.CERTIFICATE_PRE_EXPIRY_ENABLED = True
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DEFAULT_FROM_EMAIL = "noreply@expera.ge"

    already_sent_at = timezone.now() - timedelta(hours=1)
    cert = _certificate(_experience(), pre_expiry_email_sent_at=already_sent_at)

    send_pre_expiry_certificate_to_recipient.run(str(cert.id), "ru")

    assert mail.outbox == []
    cert.refresh_from_db()
    # Стамп не перезаписан.
    assert cert.pre_expiry_email_sent_at == already_sent_at


@pytest.mark.django_db
def test_worker_falls_back_to_buyer_email(settings):
    settings.CERTIFICATE_PRE_EXPIRY_ENABLED = True
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DEFAULT_FROM_EMAIL = "noreply@expera.ge"

    cert = _certificate(_experience(), recipient_email="")

    send_pre_expiry_certificate_to_recipient.run(str(cert.id), "ru")

    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["buyer@example.com"]


@pytest.mark.django_db
@pytest.mark.parametrize(
    "overrides",
    [
        {"refunded_at": timezone.now()},
        {"balance_gel": Decimal("0.00")},
        {"days_to_expiry": -1},
    ],
    ids=["refunded", "used", "already_expired"],
)
def test_worker_skips_ineligible(settings, overrides):
    settings.CERTIFICATE_PRE_EXPIRY_ENABLED = True
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DEFAULT_FROM_EMAIL = "noreply@expera.ge"

    cert = _certificate(_experience(), **overrides)

    send_pre_expiry_certificate_to_recipient.run(str(cert.id), "ru")

    assert mail.outbox == []
    cert.refresh_from_db()
    assert cert.pre_expiry_email_sent_at is None


@pytest.mark.django_db
def test_scan_noop_when_disabled(settings, monkeypatch):
    settings.CERTIFICATE_PRE_EXPIRY_ENABLED = False

    calls = []
    monkeypatch.setattr(
        send_pre_expiry_certificate_to_recipient,
        "delay",
        lambda *args, **kwargs: calls.append(args),
    )

    _certificate(_experience())

    assert send_pre_expiry_certificates() == 0
    assert calls == []


@pytest.mark.django_db
def test_scan_enqueues_only_eligible(settings, monkeypatch):
    settings.CERTIFICATE_PRE_EXPIRY_ENABLED = True
    settings.CERTIFICATE_PRE_EXPIRY_DAYS = 30

    calls = []
    monkeypatch.setattr(
        send_pre_expiry_certificate_to_recipient,
        "delay",
        lambda *args, **kwargs: calls.append(args),
    )

    # В окне (истекает через 10 дней) — попадёт.
    eligible = _certificate(_experience("in-window"), days_to_expiry=10)
    # Вне окна (истекает через 90 дней) — пропуск.
    _certificate(_experience("out-of-window"), days_to_expiry=90)
    # Уже истёк — пропуск.
    _certificate(_experience("expired"), days_to_expiry=-1)
    # Возвращён — пропуск.
    _certificate(_experience("refunded"), days_to_expiry=10, refunded_at=timezone.now())
    # Использован — пропуск.
    _certificate(_experience("used"), days_to_expiry=10, balance_gel=Decimal("0.00"))
    # Уже отправлено — пропуск.
    _certificate(
        _experience("already-sent"),
        days_to_expiry=10,
        pre_expiry_email_sent_at=timezone.now(),
    )

    count = send_pre_expiry_certificates()

    assert count == 1
    assert len(calls) == 1
    assert calls[0][0] == str(eligible.id)
    assert calls[0][1] == "ru"

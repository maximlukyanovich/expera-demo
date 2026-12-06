from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience
from payments.models import Order, OrderStatus


@pytest.mark.django_db
def test_payments_start_stub_creates_certificate_and_paid_order(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    Experience.objects.create(
        slug="spa-massage",
        title="SPA Massage",
        city=city,
        price_gel=Decimal("180.00"),
        is_active=True,
        is_approved=True,
    )

    response = client.post(
        "/api/payments/start/",
        data={
            "experience_slug": "spa-massage",
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
            "locale": "ru",
            "valid_from": timezone.now().isoformat(),
            "payment_method": "card",
        },
        content_type="application/json",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "stub"
    assert body["status"] == "succeeded"
    assert "certificate_public_id" in body

    order = Order.objects.select_related("certificate").get()
    assert order.status == OrderStatus.PAID
    assert order.certificate_id is not None
    assert str(order.certificate.public_id) == str(body["certificate_public_id"])


@pytest.mark.django_db
def test_order_status_endpoint_returns_certificate_public_id(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    Experience.objects.create(
        slug="karting",
        title="Karting",
        city=city,
        price_gel=Decimal("120.00"),
        is_active=True,
        is_approved=True,
    )

    client.post(
        "/api/payments/start/",
        data={
            "experience_slug": "karting",
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
            "locale": "en",
            "valid_from": timezone.now().isoformat(),
            "payment_method": "card",
        },
        content_type="application/json",
    )

    order = Order.objects.select_related("certificate").get()
    response = client.get(f"/api/payments/orders/{order.id}/")

    assert response.status_code == 200
    body = response.json()
    assert body["order_id"] == str(order.id)
    assert body["status"] == "paid"
    assert body["certificate_public_id"] == str(order.certificate.public_id)


@pytest.mark.django_db
def test_payments_start_records_accepted_offer_version(client, settings):
    """Заказ фиксирует принятую версию оферты и момент акцепта (FU4)."""
    settings.LEGAL_OFFER_VERSION = "15.04.2026"

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    Experience.objects.create(
        slug="spa-offer-version",
        title="SPA Massage",
        city=city,
        price_gel=Decimal("180.00"),
        is_active=True,
        is_approved=True,
    )

    before = timezone.now()
    response = client.post(
        "/api/payments/start/",
        data={
            "experience_slug": "spa-offer-version",
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
            "locale": "ru",
            "valid_from": timezone.now().isoformat(),
            "payment_method": "card",
        },
        content_type="application/json",
    )

    assert response.status_code == 200
    order = Order.objects.get()
    assert order.offer_version == "15.04.2026"
    assert order.offer_accepted_at is not None
    assert order.offer_accepted_at >= before


@pytest.mark.django_db
def test_payments_start_requires_captcha_when_enabled(client, settings):
    settings.CAPTCHA_ENABLED = True

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    Experience.objects.create(
        slug="spa-massage-captcha",
        title="SPA Massage",
        city=city,
        price_gel=Decimal("180.00"),
        is_active=True,
        is_approved=True,
    )

    response = client.post(
        "/api/payments/start/",
        data={
            "experience_slug": "spa-massage-captcha",
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
            "locale": "ru",
            "valid_from": timezone.now().isoformat(),
            "payment_method": "card",
        },
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "captcha_required"
    assert Order.objects.count() == 0


@pytest.mark.django_db
def test_payments_start_calls_captcha_verification(client, settings, monkeypatch):
    settings.CAPTCHA_ENABLED = True

    called = {"value": False}

    def fake_verify(token, remote_ip=None):
        called["value"] = True

    monkeypatch.setattr("suggestions.services.captcha.verify_captcha_token", fake_verify)

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    Experience.objects.create(
        slug="spa-massage-captcha-ok",
        title="SPA Massage",
        city=city,
        price_gel=Decimal("180.00"),
        is_active=True,
        is_approved=True,
    )

    response = client.post(
        "/api/payments/start/",
        data={
            "experience_slug": "spa-massage-captcha-ok",
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
            "locale": "ru",
            "valid_from": timezone.now().isoformat(),
            "payment_method": "card",
            "captcha_token": "token",
        },
        content_type="application/json",
    )

    assert response.status_code == 200
    assert called["value"] is True


@pytest.mark.django_db
def test_payments_start_records_early_performance_consent(client):
    """Согласие на раннее оказание фиксируется на заказе с меткой времени."""
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    Experience.objects.create(
        slug="spa-early-consent",
        title="SPA Massage",
        city=city,
        price_gel=Decimal("180.00"),
        is_active=True,
        is_approved=True,
    )

    response = client.post(
        "/api/payments/start/",
        data={
            "experience_slug": "spa-early-consent",
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
            "locale": "ru",
            "valid_from": timezone.now().isoformat(),
            "early_performance_consent": True,
        },
        content_type="application/json",
    )

    assert response.status_code == 200
    order = Order.objects.get()
    assert order.early_performance_consent is True
    assert order.early_performance_consented_at is not None


@pytest.mark.django_db
def test_payments_start_ignores_consent_outside_withdrawal_window(client):
    """Для даты начала дальше 14 дней согласие не имеет смысла и игнорируется
    (чекбокс на чекауте в этом случае не показывается)."""
    from datetime import timedelta

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    Experience.objects.create(
        slug="spa-late-start",
        title="SPA Massage",
        city=city,
        price_gel=Decimal("180.00"),
        is_active=True,
        is_approved=True,
    )

    response = client.post(
        "/api/payments/start/",
        data={
            "experience_slug": "spa-late-start",
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
            "locale": "ru",
            "valid_from": (timezone.now() + timedelta(days=30)).isoformat(),
            "early_performance_consent": True,
        },
        content_type="application/json",
    )

    assert response.status_code == 200
    order = Order.objects.get()
    assert order.early_performance_consent is False
    assert order.early_performance_consented_at is None

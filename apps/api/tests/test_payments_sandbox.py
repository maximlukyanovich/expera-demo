"""Sandbox-провайдер: старт → fake-bank редирект, resolve → исходы (Фаза 0.T)."""
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience
from payments.models import Order, OrderStatus, Payment, PaymentProvider, PaymentStatus


def _make_experience(slug: str = "spa-sbx") -> Experience:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug, title=slug, city=city, price_gel=Decimal("180.00"),
        is_active=True, is_approved=True,
    )


def _make_order_payment(amount: str = "180.00"):
    exp = _make_experience()
    order = Order.objects.create(
        status=OrderStatus.PENDING, currency="GEL", amount_gel=Decimal(amount),
        experience=exp, buyer_email="b@example.com", recipient_email="b@example.com",
        valid_from=timezone.now(),
    )
    payment = Payment.objects.create(
        order=order, provider=PaymentProvider.TBC, status=PaymentStatus.REDIRECTED,
        currency="GEL", amount_gel=Decimal(amount), provider_transaction_id=str(order.id),
    )
    return order, payment


@pytest.mark.django_db
def test_sandbox_start_redirects_to_sandbox_page(client, settings):
    settings.PAYMENTS_MODE = "provider"
    settings.PAYMENTS_PROVIDER = "sandbox"
    settings.PAYMENTS_PUBLIC_WEB_BASE_URL = "http://localhost:3000"
    _make_experience("spa-start")

    resp = client.post(
        "/api/payments/start/",
        data={
            "experience_slug": "spa-start", "buyer_email": "b@example.com",
            "locale": "ru", "valid_from": timezone.now().isoformat(),
        },
        content_type="application/json",
    )

    assert resp.status_code == 201
    body = resp.json()
    assert body["mode"] == "provider"
    assert "/ru/checkout/sandbox" in body["redirect_url"]
    assert Order.objects.get().status == OrderStatus.PENDING


@pytest.mark.django_db
def test_sandbox_resolve_success_creates_certificate(client, settings):
    settings.PAYMENTS_PROVIDER = "sandbox"
    order, _ = _make_order_payment()

    resp = client.post(
        "/api/payments/sandbox/resolve/",
        data={"order_id": str(order.id), "outcome": "success"},
        content_type="application/json",
    )

    assert resp.status_code == 200
    order.refresh_from_db()
    assert order.status == OrderStatus.PAID
    assert order.certificate_id is not None
    assert resp.json()["certificate_public_id"]


@pytest.mark.django_db
def test_sandbox_resolve_failure(client, settings):
    settings.PAYMENTS_PROVIDER = "sandbox"
    order, _ = _make_order_payment()

    resp = client.post(
        "/api/payments/sandbox/resolve/",
        data={"order_id": str(order.id), "outcome": "failure"},
        content_type="application/json",
    )

    assert resp.status_code == 200
    order.refresh_from_db()
    assert order.status == OrderStatus.FAILED
    assert order.certificate_id is None


@pytest.mark.django_db
def test_sandbox_resolve_cancel(client, settings):
    settings.PAYMENTS_PROVIDER = "sandbox"
    order, _ = _make_order_payment()

    resp = client.post(
        "/api/payments/sandbox/resolve/",
        data={"order_id": str(order.id), "outcome": "cancel"},
        content_type="application/json",
    )

    assert resp.status_code == 200
    order.refresh_from_db()
    assert order.status == OrderStatus.CANCELLED


@pytest.mark.django_db
def test_sandbox_resolve_gated_when_not_sandbox(client, settings):
    settings.PAYMENTS_PROVIDER = "tbc"
    order, _ = _make_order_payment()

    resp = client.post(
        "/api/payments/sandbox/resolve/",
        data={"order_id": str(order.id), "outcome": "success"},
        content_type="application/json",
    )

    assert resp.status_code == 404

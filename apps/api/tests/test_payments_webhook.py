"""Гигиена webhook + PII на статусе заказа (Фаза 0.2).

Покрывает: сверку суммы BOG-webhook (через fetch_details), fail-closed политику
(BOG без секрета / TBC с пустым allowlist), отсутствие PII в ответе статуса заказа.
"""
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience
from payments.models import Order, OrderStatus, Payment, PaymentProvider, PaymentStatus
from payments.providers.base import PaymentDetails


def _make_experience(slug: str = "spa-wh") -> Experience:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug, title=slug, city=city, price_gel=Decimal("180.00"),
        is_active=True, is_approved=True,
    )


def _make_order_payment(provider, *, amount: str = "180.00", provider_tx: str = ""):
    exp = _make_experience()
    order = Order.objects.create(
        status=OrderStatus.CREATED, currency="GEL", amount_gel=Decimal(amount),
        experience=exp, buyer_email="b@example.com", recipient_email="b@example.com",
        valid_from=timezone.now(),
    )
    payment = Payment.objects.create(
        order=order, provider=provider, status=PaymentStatus.REDIRECTED,
        currency="GEL", amount_gel=Decimal(amount), provider_transaction_id=provider_tx,
    )
    return order, payment


class _FakeBog:
    """Фейковый BOG-провайдер: валидная подпись + управляемые детали receipt."""

    def __init__(self, *, amount: str, currency: str = "GEL"):
        self._amount = amount
        self._currency = currency

    def verify_webhook_signature(self, raw_body, signature_header):
        return True

    def fetch_details(self, *, provider_transaction_id):
        return PaymentDetails(status="success", raw={}, amount=self._amount, currency=self._currency)


# --- BOG: сверка суммы -------------------------------------------------------


@pytest.mark.django_db
def test_bog_webhook_amount_match_creates_certificate(client, settings, monkeypatch):
    settings.PAYMENTS_MODE = "provider"
    settings.PAYMENTS_WEBHOOK_FAIL_CLOSED = False
    order, payment = _make_order_payment(PaymentProvider.BOG, amount="180.00")
    monkeypatch.setattr("payments.views.build_bog_provider", lambda: _FakeBog(amount="180.00"))

    resp = client.post(
        "/api/payments/webhook/bog/",
        data={"status": "success", "order_id": "bog-1", "shop_order_id": str(payment.id)},
        content_type="application/json",
    )

    assert resp.status_code == 200
    order.refresh_from_db()
    assert order.status == OrderStatus.PAID
    assert order.certificate_id is not None


@pytest.mark.django_db
def test_bog_webhook_amount_mismatch_fails(client, settings, monkeypatch):
    settings.PAYMENTS_MODE = "provider"
    settings.PAYMENTS_WEBHOOK_FAIL_CLOSED = False
    order, payment = _make_order_payment(PaymentProvider.BOG, amount="180.00")
    # receipt отдаёт другую сумму → колбэк не должен привести к выпуску сертификата
    monkeypatch.setattr("payments.views.build_bog_provider", lambda: _FakeBog(amount="5.00"))

    resp = client.post(
        "/api/payments/webhook/bog/",
        data={"status": "success", "order_id": "bog-1", "shop_order_id": str(payment.id)},
        content_type="application/json",
    )

    assert resp.status_code == 200  # webhook всегда 200
    order.refresh_from_db()
    assert order.status == OrderStatus.FAILED
    assert order.certificate_id is None


# --- Fail-closed -------------------------------------------------------------


@pytest.mark.django_db
def test_bog_webhook_fail_closed_without_secret(client, settings):
    settings.PAYMENTS_MODE = "provider"
    settings.PAYMENTS_WEBHOOK_FAIL_CLOSED = True
    settings.PAYMENTS_BOG = {**settings.PAYMENTS_BOG, "WEBHOOK_SECRET": ""}
    order, payment = _make_order_payment(PaymentProvider.BOG)

    resp = client.post(
        "/api/payments/webhook/bog/",
        data={"status": "success", "order_id": "bog-1", "shop_order_id": str(payment.id)},
        content_type="application/json",
    )

    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "webhook_not_configured"
    order.refresh_from_db()
    assert order.status == OrderStatus.CREATED
    assert order.certificate_id is None


@pytest.mark.django_db
def test_tbc_webhook_fail_closed_empty_allowlist(client, settings):
    settings.PAYMENTS_MODE = "provider"
    settings.PAYMENTS_WEBHOOK_FAIL_CLOSED = True
    settings.PAYMENTS_TBC_CALLBACK_IP_ALLOWLIST = []
    _make_order_payment(PaymentProvider.TBC, provider_tx="tbc-1")

    resp = client.post(
        "/api/payments/webhook/tbc/",
        data={"PaymentId": "tbc-1"},
        content_type="application/json",
    )

    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "webhook_not_configured"


# --- PII на статусе заказа ---------------------------------------------------


@pytest.mark.django_db
def test_order_status_has_no_pii(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    Experience.objects.create(
        slug="spa-pii", title="SPA", city=city, price_gel=Decimal("120.00"),
        is_active=True, is_approved=True,
    )
    start = client.post(
        "/api/payments/start/",
        data={
            "experience_slug": "spa-pii", "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True, "locale": "ru",
            "valid_from": timezone.now().isoformat(),
        },
        content_type="application/json",
    )
    assert start.status_code == 200

    order = Order.objects.get()
    resp = client.get(f"/api/payments/orders/{order.id}/")

    assert resp.status_code == 200
    body = resp.json()
    assert "buyer_email" not in body
    assert "recipient_email" not in body
    assert body["status"] == "paid"
    assert body["certificate_public_id"]

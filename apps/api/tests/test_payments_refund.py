"""Программные возвраты (Фаза 0.3): сервис, гарды, аннулирование сертификата, admin-fallback."""
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience
from certificates.models import Certificate, CertificateActivation
from certificates.serializers import CertificateSerializer
from payments.models import (
    Order,
    OrderStatus,
    Payment,
    PaymentProvider,
    PaymentStatus,
    Refund,
    RefundStatus,
)
from payments.services.certificates import create_certificate_for_paid_order
from payments.services.refunds import (
    RefundError,
    complete_refund_manually,
    refund_payment,
)


def _make_experience(slug: str = "spa-refund") -> Experience:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug, title=slug, city=city, price_gel=Decimal("180.00"),
        is_active=True, is_approved=True,
    )


def _make_paid(amount: str = "180.00", provider: str = PaymentProvider.SANDBOX):
    """Оплаченный заказ с выпущенным сертификатом (как после успешного webhook/sandbox-resolve)."""
    exp = _make_experience()
    order = Order.objects.create(
        status=OrderStatus.PAID, currency="GEL", amount_gel=Decimal(amount),
        experience=exp, buyer_email="b@example.com", recipient_email="b@example.com",
        valid_from=timezone.now(),
    )
    certificate = create_certificate_for_paid_order(order=order)
    order.certificate = certificate
    order.save(update_fields=["certificate"])
    payment = Payment.objects.create(
        order=order, provider=provider, status=PaymentStatus.SUCCEEDED,
        currency="GEL", amount_gel=Decimal(amount), provider_transaction_id=str(order.id),
    )
    return order, payment, certificate


@pytest.mark.django_db
def test_refund_success_voids_certificate():
    order, payment, certificate = _make_paid()

    refund = refund_payment(payment, reason="duplicate charge")

    assert refund.status == RefundStatus.COMPLETED
    assert refund.amount_gel == Decimal("180.00")
    assert refund.provider_refund_id  # stub возвращает payId
    order.refresh_from_db()
    payment.refresh_from_db()
    certificate.refresh_from_db()
    assert order.status == OrderStatus.REFUNDED
    assert payment.status == PaymentStatus.REFUNDED
    assert certificate.refunded_at is not None


@pytest.mark.django_db
def test_serializer_status_refunded():
    _, payment, certificate = _make_paid()
    refund_payment(payment)
    certificate.refresh_from_db()

    data = CertificateSerializer(certificate).data
    assert data["status"] == "refunded"


@pytest.mark.django_db
def test_activate_blocked_when_refunded(client):
    _, payment, certificate = _make_paid()
    refund_payment(payment)

    resp = client.post(f"/api/certificates/{certificate.public_id}/activate/")

    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "certificate_refunded"


@pytest.mark.django_db
def test_refund_blocked_when_activated():
    _, payment, certificate = _make_paid()
    CertificateActivation.objects.create(
        certificate=certificate,
        experience=certificate.gifted_experience or _make_experience("spa-act"),
        locked_price_gel=Decimal("180.00"),
    )

    with pytest.raises(RefundError) as exc:
        refund_payment(payment)

    assert exc.value.code == "certificate_activated"
    certificate.refresh_from_db()
    assert certificate.refunded_at is None


@pytest.mark.django_db
def test_refund_blocked_when_not_paid():
    _, payment, _ = _make_paid()
    Order.objects.filter(id=payment.order_id).update(status=OrderStatus.PENDING)

    with pytest.raises(RefundError) as exc:
        refund_payment(payment)

    assert exc.value.code == "order_not_paid"


@pytest.mark.django_db
def test_refund_provider_error_marks_failed(monkeypatch):
    order, payment, certificate = _make_paid()

    def _boom(self, *, provider_transaction_id, amount=None):
        raise RuntimeError("bank down")

    monkeypatch.setattr("payments.providers.stub.StubPaymentProvider.refund", _boom)

    refund = refund_payment(payment)

    assert refund.status == RefundStatus.FAILED
    order.refresh_from_db()
    payment.refresh_from_db()
    certificate.refresh_from_db()
    # Статусы и сертификат не тронуты — возврат можно повторить/завершить вручную.
    assert order.status == OrderStatus.PAID
    assert payment.status == PaymentStatus.SUCCEEDED
    assert certificate.refunded_at is None


@pytest.mark.django_db
def test_refund_idempotent():
    order, payment, certificate = _make_paid()

    first = refund_payment(payment)
    second = refund_payment(payment)

    assert first.id == second.id
    assert Refund.objects.filter(payment=payment, status=RefundStatus.COMPLETED).count() == 1
    certificate.refresh_from_db()
    assert certificate.refunded_at is not None


@pytest.mark.django_db
def test_manual_fallback_completes():
    order, payment, certificate = _make_paid()
    refund = Refund.objects.create(
        payment=payment, status=RefundStatus.REQUESTED, amount_gel=payment.amount_gel,
    )

    completed = complete_refund_manually(refund, reference="BANK-REF-42")

    assert completed.status == RefundStatus.COMPLETED
    assert completed.reference == "BANK-REF-42"
    order.refresh_from_db()
    payment.refresh_from_db()
    certificate.refresh_from_db()
    assert order.status == OrderStatus.REFUNDED
    assert payment.status == PaymentStatus.REFUNDED
    assert certificate.refunded_at is not None

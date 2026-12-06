"""Сервис программных возвратов (Phase 0.3).

Инициируется оператором из админки. Два пути завершения:
- `refund_payment` — программный вызов refund-API провайдера (детерминированно в sandbox);
- `complete_refund_manually` — ручной fallback без вызова API (возврат сделан оператором
  в кабинете банка), с теми же side-effects.

Общие правила: возврат только до активации сертификата и только полный (частичный не
предусмотрен, Refund Policy §5). При завершении сертификат аннулируется
(`Certificate.refunded_at`), что блокирует активацию. Аудит — в `PaymentLog`.
"""

import logging
from dataclasses import dataclass
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from certificates.models import Certificate
from payments.models import (
    Order,
    OrderStatus,
    Payment,
    PaymentLog,
    PaymentLogDirection,
    PaymentStatus,
    Refund,
    RefundStatus,
)
from payments.providers import build_provider


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RefundError(Exception):
    code: str
    message: str


def resolve_provider_for_payment(payment: Payment):
    """Провайдер для возврата существующего платежа — по сохранённому Payment.provider."""
    return build_provider(payment.provider)


def _validate_refundable(order: Order, payment: Payment, amount) -> None:
    """Общие гарды возврата. Бросает RefundError при нарушении."""
    if order.status == OrderStatus.REFUNDED:
        raise RefundError(code="already_refunded", message="Заказ уже возвращён.")
    if order.status != OrderStatus.PAID:
        raise RefundError(code="order_not_paid", message="Возврат возможен только для оплаченного заказа.")
    if not order.certificate_id:
        raise RefundError(code="certificate_missing", message="У заказа нет сертификата.")
    # Возврат только до активации: любая активация означает использование сертификата.
    if order.certificate.activations.exists():
        raise RefundError(
            code="certificate_activated",
            message="Возврат невозможен: сертификат уже активирован.",
        )
    # Частичный возврат не предусмотрен.
    if amount is not None and Decimal(str(amount)) != Decimal(str(payment.amount_gel)):
        raise RefundError(code="partial_not_supported", message="Частичный возврат не предусмотрен.")


def _apply_refund_side_effects(order: Order, payment: Payment, now) -> None:
    """Side-effects завершённого возврата: статусы Order/Payment → REFUNDED + аннулирование сертификата."""
    Order.objects.filter(id=order.id).update(status=OrderStatus.REFUNDED)
    Payment.objects.filter(id=payment.id).update(status=PaymentStatus.REFUNDED)
    if order.certificate_id:
        Certificate.objects.filter(id=order.certificate_id, refunded_at__isnull=True).update(refunded_at=now)


def refund_payment(payment: Payment, *, amount=None, reason: str = "", actor=None) -> Refund:
    """Программный возврат: гарды → вызов refund-API провайдера → аннулирование сертификата.

    Идемпотентно и под блокировкой заказа (одновременные вызовы сериализуются). Полный
    возврат. При ошибке провайдера Refund → FAILED, статусы Order/Payment и сертификат
    не трогаются (можно повторить или закрыть ручным fallback'ом).
    """
    now = timezone.now()

    with transaction.atomic():
        order = Order.objects.select_for_update(of=("self",)).get(id=payment.order_id)

        # Идемпотентность: уже успешно возвращён — возвращаем существующий возврат.
        completed = payment.refunds.filter(status=RefundStatus.COMPLETED).order_by("-created_at").first()
        if completed:
            return completed
        # Защита от двойного возврата: параллельный вызов уже в процессе.
        if payment.refunds.filter(status=RefundStatus.PROCESSING).exists():
            raise RefundError(code="refund_in_progress", message="Возврат уже выполняется.")

        _validate_refundable(order, payment, amount)

        refund = Refund.objects.create(
            payment=payment,
            status=RefundStatus.PROCESSING,
            amount_gel=payment.amount_gel,  # полный возврат
            reason=reason,
            created_by=actor,
        )

    # Сетевой вызов провайдера — вне транзакции, чтобы не держать блокировку заказа.
    provider = resolve_provider_for_payment(payment)
    try:
        result = provider.refund(provider_transaction_id=payment.provider_transaction_id, amount=None)
    except Exception as exc:  # noqa: BLE001 — любая ошибка банк-API = FAILED
        logger.warning("refund_provider_error: payment=%s err=%s", payment.id, exc)
        Refund.objects.filter(id=refund.id).update(status=RefundStatus.FAILED)
        PaymentLog.objects.create(
            payment=payment,
            direction=PaymentLogDirection.OUTBOUND,
            event="refund_failed",
            payload={"error": str(exc)},
            meta={"refund_id": str(refund.id)},
        )
        refund.refresh_from_db()
        return refund

    provider_refund_id = ""
    if isinstance(result, dict):
        provider_refund_id = str(result.get("refundId") or result.get("id") or result.get("payId") or "")

    with transaction.atomic():
        order = Order.objects.select_for_update(of=("self",)).get(id=payment.order_id)
        Refund.objects.filter(id=refund.id).update(
            status=RefundStatus.COMPLETED,
            provider_refund_id=provider_refund_id,
            completed_at=now,
        )
        _apply_refund_side_effects(order, payment, now)

    PaymentLog.objects.create(
        payment=payment,
        direction=PaymentLogDirection.OUTBOUND,
        event="refund_completed",
        payload=result if isinstance(result, dict) else {"raw": str(result)},
        meta={"refund_id": str(refund.id)},
    )
    refund.refresh_from_db()
    return refund


def complete_refund_manually(refund: Refund, *, receipt=None, reference: str = "", actor=None) -> Refund:
    """Ручной fallback: возврат выполнен оператором в кабинете банка (без вызова API).

    Применяет те же side-effects (Order/Payment → REFUNDED, аннулирование сертификата)
    и переводит Refund в COMPLETED. Используется, когда банк-API недоступен/не провалидирован.
    """
    now = timezone.now()
    payment = refund.payment

    with transaction.atomic():
        order = Order.objects.select_for_update(of=("self",)).get(id=payment.order_id)
        _validate_refundable(order, payment, refund.amount_gel)

        refund.status = RefundStatus.COMPLETED
        refund.completed_at = now
        if reference:
            refund.reference = reference
        if actor is not None:
            refund.created_by = actor
        if receipt is not None:
            refund.receipt = receipt
        refund.save()
        _apply_refund_side_effects(order, payment, now)

    PaymentLog.objects.create(
        payment=payment,
        direction=PaymentLogDirection.OUTBOUND,
        event="refund_manual",
        payload={"reference": reference},
        meta={"refund_id": str(refund.id)},
    )
    refund.refresh_from_db()
    return refund

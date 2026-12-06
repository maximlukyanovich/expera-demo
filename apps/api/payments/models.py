import os
import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models

from catalog.models import Experience, ExperienceOption
from certificates.models import Certificate


class OrderStatus(models.TextChoices):
    CREATED = "created", "Created"
    PENDING = "pending", "Pending"
    PAID = "paid", "Paid"
    FAILED = "failed", "Failed"
    CANCELLED = "cancelled", "Cancelled"
    REFUNDED = "refunded", "Refunded"


class PaymentProvider(models.TextChoices):
    TBC = "tbc", "TBC"
    BOG = "bog", "BOG"
    # Только dev/e2e (fake-bank флоу, см. docs/guides/flows/payments.md). В production запрещён.
    SANDBOX = "sandbox", "Sandbox"


class PaymentStatus(models.TextChoices):
    CREATED = "created", "Created"
    REDIRECTED = "redirected", "Redirected"
    SUCCEEDED = "succeeded", "Succeeded"
    FAILED = "failed", "Failed"
    CANCELLED = "cancelled", "Cancelled"
    REFUNDED = "refunded", "Refunded"


class RefundStatus(models.TextChoices):
    REQUESTED = "requested", "Requested"
    PROCESSING = "processing", "Processing"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"
    REJECTED = "rejected", "Rejected"


def refund_receipt_upload_to(instance, filename):
    """Путь квитанции о возврате: payments/refund-receipts/{refund_id}/{uuid8}.{ext}"""
    ext = os.path.splitext(filename)[1].lower()
    uid = uuid.uuid4().hex[:8]
    return f"payments/refund-receipts/{instance.id}/{uid}{ext}"


class Order(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    status = models.CharField(
        max_length=16,
        choices=OrderStatus.choices,
        default=OrderStatus.CREATED,
        db_index=True,
    )

    currency = models.CharField(max_length=3, default="GEL")
    amount_gel = models.DecimalField(max_digits=10, decimal_places=2)

    experience = models.ForeignKey(
        Experience,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    experience_option = models.ForeignKey(
        ExperienceOption,
        on_delete=models.PROTECT,
        related_name="orders",
        null=True,
        blank=True,
    )

    buyer_email = models.EmailField()
    recipient_email = models.EmailField()
    recipient_name = models.CharField(max_length=100, blank=True)
    sender_message = models.TextField(blank=True)

    # Антифрод: солёный SHA-256 хеш IP покупателя для velocity-лимитов.
    # См. payments/services/rate_limiter.py.
    ip_hash = models.CharField(max_length=64, blank=True, default="")

    locale = models.CharField(max_length=2, default="ru", db_index=True)
    valid_from = models.DateTimeField()

    # Доказательство принятия оферты: какую версию (дату публикации) оферты
    # покупатель принял и когда. Версия — серверная константа `LEGAL_OFFER_VERSION`
    # на момент заказа; момент акцепта = оформление заказа на checkout.
    offer_version = models.CharField(max_length=32, blank=True, default="")
    offer_accepted_at = models.DateTimeField(null=True, blank=True)

    # Согласие Покупателя на оказание услуги до истечения 14-дневного срока
    # отказа (с подтверждением, что после полного оказания право отказа
    # утрачивается). Запрашивается на чекауте только когда дата начала действия
    # попадает в 14-дневное окно; добровольное — покупку не блокирует.
    early_performance_consent = models.BooleanField(default=False)
    early_performance_consented_at = models.DateTimeField(null=True, blank=True)

    certificate = models.OneToOneField(
        Certificate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["buyer_email", "created_at"], name="order_email_created_idx"),
            models.Index(fields=["ip_hash", "created_at"], name="order_iphash_created_idx"),
        ]

    def __str__(self) -> str:
        return f"Order {self.id}"

    @property
    def amount(self) -> Decimal:
        return self.amount_gel


class Payment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    provider = models.CharField(max_length=8, choices=PaymentProvider.choices, db_index=True)
    status = models.CharField(
        max_length=16,
        choices=PaymentStatus.choices,
        default=PaymentStatus.CREATED,
        db_index=True,
    )

    currency = models.CharField(max_length=3, default="GEL")
    amount_gel = models.DecimalField(max_digits=10, decimal_places=2)

    provider_transaction_id = models.CharField(max_length=128, blank=True, db_index=True)
    provider_redirect_url = models.URLField(blank=True)
    provider_payload = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "provider_transaction_id"],
                name="uniq_payment_provider_tx",
                condition=~models.Q(provider_transaction_id=""),
            )
        ]

    def __str__(self) -> str:
        return f"Payment {self.id} ({self.provider})"


class PaymentLogDirection(models.TextChoices):
    INBOUND = "inbound", "Inbound"
    OUTBOUND = "outbound", "Outbound"


class PaymentLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name="logs")

    direction = models.CharField(max_length=8, choices=PaymentLogDirection.choices)
    event = models.CharField(max_length=64)
    http_status = models.IntegerField(null=True, blank=True)
    payload = models.JSONField(default=dict, blank=True)
    headers = models.JSONField(default=dict, blank=True)
    meta = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class Refund(models.Model):
    """Возврат средств по платежу (Phase 0.3).

    Инициируется оператором из админки. Исполнение — программный вызов refund-API
    провайдера (payments/services/refunds.py) либо ручное подтверждение с квитанцией
    (fallback, пока банк-API не провалидирован боевыми креды). Возврат только полный:
    частичный не предусмотрен (Refund Policy §5). При завершении сертификат аннулируется
    (Certificate.refunded_at), активация блокируется. Аудит движения — в PaymentLog.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name="refunds")

    status = models.CharField(
        max_length=16,
        choices=RefundStatus.choices,
        default=RefundStatus.REQUESTED,
        db_index=True,
    )
    amount_gel = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.TextField(blank=True)

    # Идентификатор возврата на стороне провайдера (из ответа refund-API).
    provider_refund_id = models.CharField(max_length=128, blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="refunds_created",
    )

    # Ручной fallback: квитанция о возврате, выполненном оператором в кабинете банка.
    receipt = models.FileField("Квитанция о возврате", upload_to=refund_receipt_upload_to, blank=True)
    reference = models.CharField("Референс/платёж", max_length=120, blank=True)
    notes = models.TextField("Заметки", blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Refund {self.id} ({self.status})"


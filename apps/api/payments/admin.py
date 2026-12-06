from django.contrib import admin, messages

from .models import Order, Payment, PaymentLog, Refund, RefundStatus
from .services.refunds import RefundError, complete_refund_manually, refund_payment


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "status", "amount_gel", "buyer_email", "recipient_email", "created_at")
    list_filter = ("status", "locale", "created_at")
    search_fields = ("id", "buyer_email", "recipient_email")
    # Доказательство принятия оферты (FU4) — только чтение.
    readonly_fields = ("offer_version", "offer_accepted_at")


class RefundInline(admin.TabularInline):
    model = Refund
    extra = 0
    fields = ("id", "status", "amount_gel", "provider_refund_id", "created_at", "completed_at")
    readonly_fields = ("id", "status", "amount_gel", "provider_refund_id", "created_at", "completed_at")
    show_change_link = True

    def has_add_permission(self, request, obj):
        # Возврат создаётся действием «Оформить возврат», а не вручную из инлайна.
        return False


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "provider",
        "status",
        "amount_gel",
        "provider_transaction_id",
        "created_at",
    )
    list_filter = ("provider", "status", "created_at")
    search_fields = ("id", "provider_transaction_id", "order__id")
    actions = ("action_refund_programmatic",)
    inlines = (RefundInline,)

    @admin.action(description="Оформить возврат (программно)")
    def action_refund_programmatic(self, request, queryset):
        """Вызывает refund-API провайдера для выбранных платежей (полный возврат).

        Успех → сертификат аннулируется, активация блокируется. Ошибка провайдера →
        Refund в статусе FAILED (возврат можно завершить вручную с квитанцией)."""
        for payment in queryset:
            try:
                refund = refund_payment(payment, actor=request.user)
            except RefundError as exc:
                self.message_user(request, f"{payment.id}: {exc.message}", level=messages.ERROR)
                continue
            if refund.status == RefundStatus.COMPLETED:
                self.message_user(
                    request,
                    f"{payment.id}: возврат выполнен ({refund.amount_gel} GEL), сертификат аннулирован.",
                    level=messages.SUCCESS,
                )
            else:
                self.message_user(
                    request,
                    f"{payment.id}: возврат не выполнен (статус {refund.status}); "
                    f"можно завершить вручную в разделе «Возвраты».",
                    level=messages.WARNING,
                )


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "payment",
        "status",
        "amount_gel",
        "provider_refund_id",
        "created_by",
        "created_at",
        "completed_at",
    )
    list_filter = ("status", "created_at", "completed_at")
    search_fields = ("id", "payment__id", "provider_refund_id", "reference")
    raw_id_fields = ("payment",)
    readonly_fields = ("id", "provider_refund_id", "created_by", "created_at", "updated_at", "completed_at")
    actions = ("action_complete_manually",)
    fieldsets = (
        ("Возврат", {"fields": ("id", "payment", "status", "amount_gel", "reason")}),
        ("Ручной возврат (fallback)", {"fields": ("receipt", "reference", "notes")}),
        ("Провайдер / аудит", {
            "fields": ("provider_refund_id", "created_by", "created_at", "updated_at", "completed_at"),
        }),
    )

    @admin.action(description="Завершить возврат вручную (квитанция)")
    def action_complete_manually(self, request, queryset):
        """Ручной fallback: деньги возвращены оператором в кабинете банка.

        Применяет side-effects возврата (Order/Payment → REFUNDED, аннулирование
        сертификата) без вызова банк-API. Квитанцию/референс задать заранее в форме."""
        for refund in queryset:
            if refund.status == RefundStatus.COMPLETED:
                self.message_user(request, f"{refund.id}: уже завершён.", level=messages.INFO)
                continue
            try:
                complete_refund_manually(refund, actor=request.user)
            except RefundError as exc:
                self.message_user(request, f"{refund.id}: {exc.message}", level=messages.ERROR)
                continue
            self.message_user(
                request,
                f"{refund.id}: возврат отмечен выполненным вручную, сертификат аннулирован.",
                level=messages.SUCCESS,
            )


@admin.register(PaymentLog)
class PaymentLogAdmin(admin.ModelAdmin):
    list_display = ("id", "payment", "direction", "event", "http_status", "created_at")
    list_filter = ("direction", "event", "created_at")
    search_fields = ("payment__id", "payment__provider_transaction_id")

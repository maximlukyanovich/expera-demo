from rest_framework import serializers


class PaymentStartRequestSerializer(serializers.Serializer):
    experience_slug = serializers.CharField()
    experience_option_id = serializers.UUIDField(required=False, allow_null=True)

    buyer_email = serializers.EmailField()
    recipient_same_as_buyer = serializers.BooleanField(required=False, default=True)
    recipient_email = serializers.EmailField(required=False, allow_blank=True)
    recipient_name = serializers.CharField(required=False, allow_blank=True)
    sender_message = serializers.CharField(required=False, allow_blank=True)

    locale = serializers.ChoiceField(choices=("ru", "en", "ka"), required=False, default="ru")
    valid_from = serializers.DateTimeField(required=False)

    # Согласие на раннее оказание (до истечения 14-дневного срока отказа).
    # Принимается только когда дата начала действия попадает в 14-дневное окно.
    early_performance_consent = serializers.BooleanField(required=False, default=False)

    payment_method = serializers.ChoiceField(
        choices=("card", "apple_pay", "google_pay"),
        required=False,
        allow_null=True,
    )

    # Антиспам — токен Cloudflare Turnstile, проверяется на бэке.
    captcha_token = serializers.CharField(required=False, allow_blank=True)


class PaymentStartProviderResponseSerializer(serializers.Serializer):
    mode = serializers.ChoiceField(choices=("provider",))
    status = serializers.ChoiceField(choices=("redirect",))
    order_id = serializers.UUIDField()
    payment_id = serializers.UUIDField()
    redirect_url = serializers.URLField()


class PaymentStartStubResponseSerializer(serializers.Serializer):
    mode = serializers.ChoiceField(choices=("stub",))
    status = serializers.ChoiceField(choices=("succeeded",))
    certificate_public_id = serializers.UUIDField()


class OrderStatusResponseSerializer(serializers.Serializer):
    order_id = serializers.UUIDField()
    status = serializers.ChoiceField(choices=("created", "pending", "paid", "failed", "cancelled"))
    certificate_public_id = serializers.UUIDField(required=False, allow_null=True)
    valid_from = serializers.DateTimeField(required=False, allow_null=True)


class SandboxResolveRequestSerializer(serializers.Serializer):
    order_id = serializers.UUIDField()
    outcome = serializers.ChoiceField(choices=("success", "failure", "cancel"))


class TbcCallbackSerializer(serializers.Serializer):
    PaymentId = serializers.CharField()


class BogCallbackSerializer(serializers.Serializer):
    # Статус: success | error | in_progress
    status = serializers.CharField()
    # BOG internal order ID (= наш provider_transaction_id)
    order_id = serializers.CharField()
    # Наш external_order_id (= payment.id)
    shop_order_id = serializers.CharField()
    payment_hash = serializers.CharField(required=False, allow_blank=True)


from .base import BasePaymentProvider, PaymentDetails, PaymentStartResult


class StubPaymentProvider(BasePaymentProvider):
    code = "stub"

    def start_payment(self, *, order, payment, return_url: str, callback_url: str, methods: list[int] | None):
        return PaymentStartResult(
            provider_transaction_id=str(payment.id),
            redirect_url=return_url,
            raw={
                "mode": "stub",
                "order_id": str(order.id),
                "payment_id": str(payment.id),
            },
        )

    def fetch_details(self, *, provider_transaction_id: str) -> PaymentDetails:
        return PaymentDetails(status="Succeeded", raw={"mode": "stub", "payId": provider_transaction_id})

    def cancel(self, *, provider_transaction_id: str, amount: str | None = None) -> dict:
        return {"cancelled": True, "payId": provider_transaction_id, "amount": amount}

    def refund(self, *, provider_transaction_id: str, amount: str | None = None) -> dict:
        # Детерминированный успех для sandbox/e2e (без сетевых вызовов).
        return {"refunded": True, "payId": provider_transaction_id, "amount": amount}


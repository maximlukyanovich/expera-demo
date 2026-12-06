from dataclasses import dataclass


@dataclass(frozen=True)
class PaymentStartResult:
    provider_transaction_id: str
    redirect_url: str
    raw: dict


@dataclass(frozen=True)
class PaymentDetails:
    status: str
    raw: dict
    amount: str | None = None
    currency: str | None = None


class BasePaymentProvider:
    code: str

    def start_payment(self, *, order, payment, return_url: str, callback_url: str, methods: list[int] | None):
        raise NotImplementedError

    def fetch_details(self, *, provider_transaction_id: str) -> PaymentDetails:
        raise NotImplementedError

    def cancel(self, *, provider_transaction_id: str, amount: str | None = None) -> dict:
        raise NotImplementedError

    def refund(self, *, provider_transaction_id: str, amount: str | None = None) -> dict:
        """Возврат средств по захваченному платежу (Phase 0.3).

        Отличается от cancel (отмена до списания) семантически: сюда попадают уже
        оплаченные заказы. amount=None означает полный возврат.
        """
        raise NotImplementedError


from .base import BasePaymentProvider
from .bog import build_bog_provider
from .stub import StubPaymentProvider
from .tbc import build_tbc_provider


def build_provider(provider_code: str) -> BasePaymentProvider:
    """Возвращает провайдер по строковому коду (Payment.provider / settings.PAYMENTS_PROVIDER).

    sandbox → StubPaymentProvider (детерминированный успех, без сетевых вызовов).
    Используется, в частности, сервисом возврата (payments/services/refunds.py) для
    выбора провайдера по уже сохранённому Payment.provider.
    """
    if provider_code == "tbc":
        return build_tbc_provider()
    if provider_code == "bog":
        return build_bog_provider()
    if provider_code == "sandbox":
        return StubPaymentProvider()
    raise ValueError(f"Неизвестный провайдер платежей: {provider_code!r}")


__all__ = ["BasePaymentProvider", "build_provider", "build_bog_provider", "build_tbc_provider", "StubPaymentProvider"]

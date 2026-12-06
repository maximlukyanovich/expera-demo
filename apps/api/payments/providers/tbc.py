import json
from dataclasses import dataclass

import requests
from django.conf import settings
from django.core.cache import cache

from .base import BasePaymentProvider, PaymentDetails, PaymentStartResult


TBC_TOKEN_CACHE_KEY = "payments:tbc:access_token"


@dataclass(frozen=True)
class TbcConfig:
    api_base_url: str
    api_key: str
    client_id: str
    client_secret: str


class TbcPaymentProvider(BasePaymentProvider):
    code = "tbc"

    def __init__(self, config: TbcConfig):
        self._config = config

    def _get_access_token(self) -> str:
        cached = cache.get(TBC_TOKEN_CACHE_KEY)
        if cached:
            return str(cached)

        url = f"{self._config.api_base_url}/v1/tpay/access-token"
        response = requests.post(
            url,
            headers={"apikey": self._config.api_key},
            data={"client_id": self._config.client_id, "client_secret": self._config.client_secret},
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
        token = payload.get("access_token")
        if not token:
            raise ValueError("TBC access_token отсутствует в ответе")

        # Документировано: токен валиден 1 день.
        cache.set(TBC_TOKEN_CACHE_KEY, token, timeout=60 * 60 * 23)
        return str(token)

    def _headers(self) -> dict:
        token = self._get_access_token()
        return {
            "Content-Type": "application/json",
            "apikey": self._config.api_key,
            "Authorization": f"Bearer {token}",
        }

    def start_payment(self, *, order, payment, return_url: str, callback_url: str, methods: list[int] | None):
        url = f"{self._config.api_base_url}/v1/tpay/payments"

        body: dict = {
            "amount": {"currency": "GEL", "total": float(order.amount_gel)},
            "returnurl": return_url,
            "callbackUrl": callback_url,
            "preAuth": False,
            "merchantPaymentId": str(payment.id),
            "language": ("EN" if (order.locale or "ru") == "en" else "KA"),
        }
        if methods:
            body["methods"] = methods

        response = requests.post(url, headers=self._headers(), data=json.dumps(body), timeout=20)
        response.raise_for_status()
        payload = response.json()

        pay_id = payload.get("payId")
        redirect_url = payload.get("links", [{}])[0].get("uri") if isinstance(payload.get("links"), list) else None

        # Согласно докам, среди links есть Redirect URI (rel).
        if not redirect_url:
            for link in payload.get("links", []) or []:
                if isinstance(link, dict) and link.get("rel") in {"redirect", "Redirect"} and link.get("uri"):
                    redirect_url = link["uri"]

        if not pay_id or not redirect_url:
            raise ValueError("TBC create payment: отсутствует payId/redirect url")

        return PaymentStartResult(provider_transaction_id=str(pay_id), redirect_url=str(redirect_url), raw=payload)

    def fetch_details(self, *, provider_transaction_id: str) -> PaymentDetails:
        url = f"{self._config.api_base_url}/v1/tpay/payments/{provider_transaction_id}"
        response = requests.get(url, headers=self._headers(), timeout=20)
        response.raise_for_status()
        payload = response.json()
        status = payload.get("status")
        amount = None
        currency = None
        if isinstance(payload.get("amount"), dict):
            amount = str(payload["amount"].get("total")) if payload["amount"].get("total") is not None else None
            currency = payload["amount"].get("currency")
        return PaymentDetails(status=str(status), raw=payload, amount=amount, currency=currency)

    def cancel(self, *, provider_transaction_id: str, amount: str | None = None) -> dict:
        url = f"{self._config.api_base_url}/v1/tpay/payments/{provider_transaction_id}/cancel"
        body = {}
        if amount is not None:
            body["amount"] = float(amount)
        response = requests.post(url, headers=self._headers(), json=body or None, timeout=20)
        response.raise_for_status()
        try:
            return response.json()
        except ValueError:
            return {"ok": True}

    def refund(self, *, provider_transaction_id: str, amount: str | None = None) -> dict:
        # Возврат по захваченному платежу. Endpoint по офиц. докам TBC tpay,
        # НЕ провалидирован боевыми креды — см. docs/guides/flows/payments.md
        # («Статус интеграции и источник контрактов»).
        url = f"{self._config.api_base_url}/v1/tpay/payments/{provider_transaction_id}/refund"
        body = {}
        if amount is not None:
            body["amount"] = float(amount)
        response = requests.post(url, headers=self._headers(), json=body or None, timeout=20)
        response.raise_for_status()
        try:
            return response.json()
        except ValueError:
            return {"ok": True}


def build_tbc_provider() -> TbcPaymentProvider:
    cfg = getattr(settings, "PAYMENTS_TBC", None) or {}
    return TbcPaymentProvider(
        TbcConfig(
            api_base_url=cfg["API_BASE_URL"],
            api_key=cfg["API_KEY"],
            client_id=cfg["CLIENT_ID"],
            client_secret=cfg["CLIENT_SECRET"],
        )
    )


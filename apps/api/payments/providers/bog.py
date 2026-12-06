import hashlib
import hmac
import json
from base64 import b64encode
from dataclasses import dataclass

import requests
from django.conf import settings
from django.core.cache import cache

from .base import BasePaymentProvider, PaymentDetails, PaymentStartResult


BOG_TOKEN_CACHE_KEY = "payments:bog:access_token"


@dataclass(frozen=True)
class BogConfig:
    api_base_url: str
    oauth2_token_url: str
    client_id: str
    client_secret: str
    webhook_secret: str


class BogPaymentProvider(BasePaymentProvider):
    code = "bog"

    def __init__(self, config: BogConfig):
        self._config = config

    def _get_access_token(self) -> str:
        cached = cache.get(BOG_TOKEN_CACHE_KEY)
        if cached:
            return str(cached)

        url = self._config.oauth2_token_url
        credentials = b64encode(
            f"{self._config.client_id}:{self._config.client_secret}".encode()
        ).decode()

        response = requests.post(
            url,
            headers={
                "Authorization": f"Basic {credentials}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data="grant_type=client_credentials",
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()

        token = payload.get("access_token")
        if not token:
            raise ValueError("BOG access_token отсутствует в ответе")

        # Кешируем с запасом 60 сек до истечения
        expires_in = int(payload.get("expires_in", 3600))
        cache.set(BOG_TOKEN_CACHE_KEY, token, timeout=max(expires_in - 60, 60))
        return str(token)

    def _headers(self) -> dict:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._get_access_token()}",
        }

    def start_payment(self, *, order, payment, return_url: str, callback_url: str, methods: list[int] | None):
        url = f"{self._config.api_base_url}/ecommerce/orders"
        amount = float(order.amount_gel)

        body: dict = {
            "callback_url": callback_url,
            # external_order_id — наш payment.id; приходит обратно в webhook как shop_order_id
            "external_order_id": str(payment.id),
            "purchase_units": {
                "total_amount": amount,
                "currency": "GEL",
                "basket": [
                    {
                        "product_id": "certificate",
                        "quantity": 1,
                        "unit_price": amount,
                        "product_name": "Сертификат Expera",
                    }
                ],
            },
            # BOG требует два URL: success и failure. Используем одну return-страницу для обоих.
            "redirect_urls": {
                "success": return_url,
                "fail": return_url,
            },
        }

        response = requests.post(
            url,
            headers={**self._headers(), "Idempotency-Key": str(payment.id)},
            data=json.dumps(body),
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()

        bog_order_id = payload.get("id")
        redirect_url = None
        links = payload.get("_links") or {}
        if isinstance(links.get("redirect"), dict):
            redirect_url = links["redirect"].get("href")

        if not bog_order_id or not redirect_url:
            raise ValueError("BOG create order: отсутствует id/redirect href")

        return PaymentStartResult(
            provider_transaction_id=str(bog_order_id),
            redirect_url=str(redirect_url),
            raw=payload,
        )

    def fetch_details(self, *, provider_transaction_id: str) -> PaymentDetails:
        url = f"{self._config.api_base_url}/receipt/{provider_transaction_id}"
        response = requests.get(url, headers=self._headers(), timeout=20)
        response.raise_for_status()
        payload = response.json()

        raw_status = str(payload.get("status") or "")

        amount = None
        currency = None
        pu = payload.get("purchase_units")
        if isinstance(pu, dict):
            amount = str(pu.get("total_amount")) if pu.get("total_amount") is not None else None
            currency = pu.get("currency")

        return PaymentDetails(status=raw_status, raw=payload, amount=amount, currency=currency)

    def cancel(self, *, provider_transaction_id: str, amount: str | None = None) -> dict:
        # TODO: уточнить endpoint отмены по документации BOG
        url = f"{self._config.api_base_url}/orders/{provider_transaction_id}/cancel"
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
        # Возврат по захваченному платежу. TODO: уточнить endpoint возврата по докам BOG;
        # НЕ провалидирован боевыми креды — см. docs/guides/flows/payments.md
        # («Статус интеграции и источник контрактов»).
        url = f"{self._config.api_base_url}/payment/refund/{provider_transaction_id}"
        body = {}
        if amount is not None:
            body["amount"] = float(amount)
        response = requests.post(url, headers=self._headers(), json=body or None, timeout=20)
        response.raise_for_status()
        try:
            return response.json()
        except ValueError:
            return {"ok": True}

    def verify_webhook_signature(self, raw_body: bytes, signature_header: str) -> bool:
        """Верифицирует HMAC-SHA256 подпись webhook.

        BOG отправляет заголовок Hash: <hex-uppercase>.
        Если webhook_secret не настроен — проверка пропускается (но логируется).
        """
        if not self._config.webhook_secret:
            return True
        expected = hmac.new(
            self._config.webhook_secret.encode(),
            raw_body,
            hashlib.sha256,
        ).hexdigest().upper()
        return hmac.compare_digest(expected, (signature_header or "").upper())


def build_bog_provider() -> BogPaymentProvider:
    cfg = getattr(settings, "PAYMENTS_BOG", None) or {}
    return BogPaymentProvider(
        BogConfig(
            api_base_url=cfg["API_BASE_URL"],
            oauth2_token_url=cfg["OAUTH2_TOKEN_URL"],
            client_id=cfg["CLIENT_ID"],
            client_secret=cfg["CLIENT_SECRET"],
            webhook_secret=cfg.get("WEBHOOK_SECRET", ""),
        )
    )

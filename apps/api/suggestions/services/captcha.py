import json
import urllib.parse
import urllib.request
from dataclasses import dataclass

from django.conf import settings
from rest_framework.response import Response


@dataclass(frozen=True)
class CaptchaError(Exception):
    code: str
    message: str
    status_code: int = 400


def enforce_captcha(captcha_token: str | None, *, remote_ip: str | None = None) -> Response | None:
    """
    Унифицированный гард для публичных эндпоинтов.

    Возвращает готовый DRF Response при ошибке (отсутствует токен / провал
    верификации / сервис недоступен) либо None, если проверка пройдена или
    выключена флагом CAPTCHA_ENABLED.
    """
    if not settings.CAPTCHA_ENABLED:
        return None

    if not captcha_token:
        return Response(
            {
                "error": {
                    "code": "captcha_required",
                    "message": "Подтвердите, что вы не робот.",
                }
            },
            status=400,
        )

    try:
        verify_captcha_token(captcha_token, remote_ip=remote_ip)
    except CaptchaError as exc:
        return Response(
            {
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                }
            },
            status=exc.status_code,
        )

    return None


def verify_captcha_token(token: str, remote_ip: str | None = None) -> None:
    # Cloudflare Turnstile совместим с форматом success/error-codes.
    verify_url = settings.CAPTCHA_VERIFY_URL
    secret = settings.CAPTCHA_SECRET_KEY

    if not verify_url or not secret:
        raise CaptchaError(
            code="captcha_not_configured",
            message="CAPTCHA включена, но не настроена на сервере.",
            status_code=500,
        )

    payload = {
        "secret": secret,
        "response": token,
    }
    if remote_ip:
        payload["remoteip"] = remote_ip

    data = urllib.parse.urlencode(payload).encode("utf-8")
    request = urllib.request.Request(verify_url, data=data, method="POST")

    try:
        with urllib.request.urlopen(
            request,
            timeout=settings.CAPTCHA_TIMEOUT_SECONDS,
        ) as response:
            body = response.read().decode("utf-8")
            result = json.loads(body)
    except Exception as exc:
        raise CaptchaError(
            code="captcha_unavailable",
            message="Сервис CAPTCHA временно недоступен.",
            status_code=503,
        ) from exc

    if not result.get("success"):
        raise CaptchaError(
            code="captcha_invalid",
            message="CAPTCHA не пройдена.",
            status_code=400,
        )

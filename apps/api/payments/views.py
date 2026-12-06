import logging
from datetime import datetime, timedelta
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Experience, ExperienceOption

from .models import Order, OrderStatus, Payment, PaymentLog, PaymentLogDirection, PaymentProvider, PaymentStatus
from .providers.base import PaymentStartResult
from .providers.bog import build_bog_provider
from .providers.tbc import build_tbc_provider
from .serializers import (
    BogCallbackSerializer,
    OrderStatusResponseSerializer,
    PaymentStartProviderResponseSerializer,
    PaymentStartRequestSerializer,
    PaymentStartStubResponseSerializer,
    SandboxResolveRequestSerializer,
    TbcCallbackSerializer,
)
from .services.certificates import create_certificate_for_paid_order
from .services.pricing import compute_amount_gel
from .services.rate_limiter import PaymentVelocityLimiter, RateLimitError
from .throttles import PaymentStartRateThrottle
from .utils import get_client_ip
from suggestions.services.captcha import enforce_captcha
from suggestions.utils import hash_with_salt


logger = logging.getLogger(__name__)


def _mark_order_payment_failed(payment, raw) -> None:
    """Помечает заказ и платёж как FAILED (не трогая уже успешные)."""
    Order.objects.filter(id=payment.order_id).exclude(status=OrderStatus.PAID).update(status=OrderStatus.FAILED)
    Payment.objects.filter(id=payment.id).exclude(status=PaymentStatus.SUCCEEDED).update(
        status=PaymentStatus.FAILED,
        provider_payload=raw,
    )


def _amount_currency_ok(details, payment) -> bool:
    """Целостность колбэка: валюта GEL и сумма деталей == сумме заказа.

    Если провайдер не вернул сумму/валюту — считаем ок (нечего сверять).
    Используется в обоих webhook-ветках (TBC и BOG).
    """
    if details.currency and str(details.currency).upper() != "GEL":
        logger.warning("payments_webhook_currency_mismatch: payment=%s got=%s", payment.id, details.currency)
        return False
    if details.amount is not None:
        got = Decimal(str(details.amount)).quantize(Decimal("0.01"))
        expected = Decimal(str(payment.order.amount_gel)).quantize(Decimal("0.01"))
        if got != expected:
            logger.warning(
                "payments_webhook_amount_mismatch: payment=%s got=%s expected=%s",
                payment.id, got, expected,
            )
            return False
    return True


def _provider_choice(payments_provider: str) -> str:
    """Маппит settings.PAYMENTS_PROVIDER в значение PaymentProvider для поля Payment.provider."""
    return {
        "tbc": PaymentProvider.TBC,
        "bog": PaymentProvider.BOG,
        "sandbox": PaymentProvider.SANDBOX,
    }.get(payments_provider, PaymentProvider.BOG)


def _finalize_paid_order(order_id):
    """Идемпотентно финализирует оплаченный заказ: создаёт сертификат и переводит
    заказ в PAID (если ещё не). Используется webhook'ами (TBC/BOG) и sandbox-resolve.
    Возвращает order."""
    with transaction.atomic():
        order = Order.objects.select_for_update(of=("self",)).select_related("certificate").get(id=order_id)
        if order.status != OrderStatus.PAID or not order.certificate_id:
            certificate = create_certificate_for_paid_order(order=order)
            order.status = OrderStatus.PAID
            order.certificate = certificate
            order.save(update_fields=["status", "certificate", "updated_at"])
    return order


@extend_schema(
    tags=["Payments"],
    summary="Режим оплаты (stub/provider)",
    responses={200: OpenApiResponse(description="OK")},
)
class PaymentsModeAPIView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        mode = getattr(settings, "PAYMENTS_MODE", "stub")
        if mode not in {"stub", "provider"}:
            mode = "stub"
        return Response({"mode": mode}, status=200)


def _get_public_api_base_url(request) -> str:
    return (getattr(settings, "PAYMENTS_PUBLIC_API_BASE_URL", "") or request.build_absolute_uri("/")).rstrip("/")


def _get_public_web_base_url(request) -> str:
    return (getattr(settings, "PAYMENTS_PUBLIC_WEB_BASE_URL", "") or "").rstrip("/")


def _tbc_methods_for_ui(payment_method: str | None) -> list[int] | None:
    if not payment_method:
        return None
    if payment_method == "card":
        return [5]
    if payment_method == "apple_pay":
        return [9]
    if payment_method == "google_pay":
        return [14]
    return None


@extend_schema(
    tags=["Payments"],
    summary="Старт оплаты (stub или redirect)",
    request=PaymentStartRequestSerializer,
    responses={
        200: OpenApiResponse(description="Stub success"),
        201: OpenApiResponse(description="Redirect to provider"),
        400: OpenApiResponse(description="Ошибки валидации"),
    },
)
class PaymentStartAPIView(APIView):
    throttle_classes = [PaymentStartRateThrottle]

    def post(self, request):
        serializer = PaymentStartRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        captcha_response = enforce_captcha(
            data.get("captcha_token"),
            remote_ip=get_client_ip(request),
        )
        if captcha_response is not None:
            return captcha_response

        experience = Experience.objects.filter(slug=data["experience_slug"], is_active=True, is_approved=True).first()
        if not experience:
            return Response({"error": {"code": "experience_not_found"}}, status=404)

        # Voucher-mode: получатель средств (партнёр) фиксируется в момент покупки.
        # Услугу без привязанного партнёра продавать нельзя — иначе получатель не определён.
        if getattr(settings, "CERTIFICATE_VOUCHER_MODE", False) and experience.partner_id is None:
            return Response(
                {
                    "error": {
                        "code": "voucher_mode_partner_required",
                        "message": "Услуга не привязана к партнёру и недоступна для покупки.",
                    }
                },
                status=400,
            )

        option = None
        option_id = data.get("experience_option_id")
        if option_id:
            option = ExperienceOption.objects.filter(id=option_id, experience=experience, is_available=True).first()
            if not option:
                return Response({"error": {"code": "option_not_found"}}, status=404)

        buyer_email = data["buyer_email"]
        recipient_same_as_buyer = data.get("recipient_same_as_buyer", True)
        recipient_email = (data.get("recipient_email") or "").strip() or buyer_email
        if recipient_same_as_buyer:
            recipient_email = buyer_email
        recipient_name = (data.get("recipient_name") or "").strip()
        sender_message = (data.get("sender_message") or "").strip()
        locale = data.get("locale") or "ru"

        valid_from = data.get("valid_from")
        if not valid_from:
            valid_from = timezone.now()
        elif isinstance(valid_from, str):
            parsed = parse_datetime(valid_from)
            valid_from = parsed or timezone.now()
        elif isinstance(valid_from, datetime):
            pass

        # Согласие на раннее оказание имеет смысл, только когда услуга может
        # быть оказана внутри 14-дневного окна отказа. Для более поздних дат
        # начала чекбокс на чекауте не показывается, а пришедшее значение
        # игнорируется.
        early_performance_consent = bool(data.get("early_performance_consent"))
        if early_performance_consent and valid_from > timezone.now() + timedelta(days=14):
            early_performance_consent = False

        amount = compute_amount_gel(experience, option)

        if amount < settings.PAYMENTS_MIN_AMOUNT_GEL or amount > settings.PAYMENTS_MAX_AMOUNT_GEL:
            logger.warning(
                "payments_amount_out_of_bounds: slug=%s amount=%s", experience.slug, amount
            )
            return Response(
                {"error": {"code": "amount_out_of_bounds", "message": "Сумма заказа вне допустимого диапазона."}},
                status=400,
            )

        # Velocity/суточные лимиты по email + IP (антифрод/AML) — до создания заказа.
        ip_hash = hash_with_salt(get_client_ip(request), settings.PAYMENTS_HASH_SALT)
        try:
            PaymentVelocityLimiter(
                email_hourly=settings.PAYMENTS_EMAIL_RATE_LIMIT_HOURLY,
                email_daily=settings.PAYMENTS_EMAIL_RATE_LIMIT_DAILY,
                ip_hourly=settings.PAYMENTS_IP_RATE_LIMIT_HOURLY,
                ip_daily=settings.PAYMENTS_IP_RATE_LIMIT_DAILY,
            ).check(buyer_email=buyer_email, ip_hash=ip_hash)
        except RateLimitError as exc:
            return Response(
                {"error": {"code": exc.code, "message": exc.message}},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        payments_mode = getattr(settings, "PAYMENTS_MODE", "stub")
        payments_provider = getattr(settings, "PAYMENTS_PROVIDER", "tbc")

        with transaction.atomic():
            order = Order.objects.create(
                status=OrderStatus.CREATED,
                currency="GEL",
                amount_gel=amount,
                experience=experience,
                experience_option=option,
                buyer_email=buyer_email,
                recipient_email=recipient_email,
                recipient_name=recipient_name,
                sender_message=sender_message,
                ip_hash=ip_hash,
                locale=locale,
                valid_from=valid_from,
                offer_version=settings.LEGAL_OFFER_VERSION,
                offer_accepted_at=timezone.now(),
                early_performance_consent=early_performance_consent,
                early_performance_consented_at=(
                    timezone.now() if early_performance_consent else None
                ),
            )
            payment = Payment.objects.create(
                order=order,
                provider=_provider_choice(payments_provider),
                status=PaymentStatus.CREATED,
                currency="GEL",
                amount_gel=amount,
            )

        if payments_mode == "stub":
            certificate = create_certificate_for_paid_order(order=order)
            Order.objects.filter(id=order.id).update(status=OrderStatus.PAID, certificate=certificate)
            Payment.objects.filter(id=payment.id).update(
                status=PaymentStatus.SUCCEEDED,
                provider_transaction_id=str(payment.id),
                provider_payload={"mode": "stub"},
            )
            payload = {
                "mode": "stub",
                "status": "succeeded",
                "certificate_public_id": str(certificate.public_id),
            }
            return Response(PaymentStartStubResponseSerializer(payload).data, status=200)

        # Provider flow
        public_api_base_url = _get_public_api_base_url(request)
        public_web_base_url = _get_public_web_base_url(request)
        if not public_web_base_url:
            return Response({"error": {"code": "web_base_url_not_configured"}}, status=500)

        return_url = f"{public_web_base_url}/{locale}/checkout/return?order={order.id}&experience={experience.slug}"
        callback_url = f"{public_api_base_url}/api/payments/webhook/{payments_provider}/"

        if payments_provider == "tbc":
            methods = _tbc_methods_for_ui(data.get("payment_method"))
            start_result = build_tbc_provider().start_payment(
                order=order, payment=payment, return_url=return_url, callback_url=callback_url, methods=methods,
            )
        elif payments_provider == "bog":
            methods = None
            start_result = build_bog_provider().start_payment(
                order=order, payment=payment, return_url=return_url, callback_url=callback_url, methods=methods,
            )
        elif payments_provider == "sandbox":
            # Dev/e2e песочница: редирект на fake-bank страницу вместо реального банка.
            # Исход выбирается на странице кнопкой и резолвится через /payments/sandbox/resolve/.
            methods = None
            sandbox_url = (
                f"{public_web_base_url}/{locale}/checkout/sandbox"
                f"?order={order.id}&experience={experience.slug}"
            )
            start_result = PaymentStartResult(
                provider_transaction_id=str(payment.id), redirect_url=sandbox_url, raw={"mode": "sandbox"},
            )
        else:
            return Response({"error": {"code": "provider_not_implemented"}}, status=500)

        Payment.objects.filter(id=payment.id).update(
            status=PaymentStatus.REDIRECTED,
            provider_transaction_id=start_result.provider_transaction_id,
            provider_redirect_url=start_result.redirect_url,
            provider_payload=start_result.raw,
        )

        PaymentLog.objects.create(
            payment=payment,
            direction=PaymentLogDirection.OUTBOUND,
            event="provider_start",
            http_status=200,
            payload=start_result.raw,
            headers={},
            meta={"return_url": return_url, "callback_url": callback_url, "methods": methods},
        )

        Order.objects.filter(id=order.id).update(status=OrderStatus.PENDING)

        payload = {
            "mode": "provider",
            "status": "redirect",
            "order_id": str(order.id),
            "payment_id": str(payment.id),
            "redirect_url": start_result.redirect_url,
        }
        return Response(PaymentStartProviderResponseSerializer(payload).data, status=201)


@extend_schema(
    tags=["Payments"],
    summary="Статус заказа",
    responses={200: OrderStatusResponseSerializer},
)
class OrderStatusAPIView(APIView):
    def get(self, request, order_id):
        order = Order.objects.filter(id=order_id).select_related("certificate").first()
        if not order:
            return Response({"error": {"code": "order_not_found"}}, status=404)

        payload = {
            "order_id": str(order.id),
            "status": order.status,
            "certificate_public_id": str(order.certificate.public_id) if order.certificate_id else None,
            "valid_from": order.valid_from.isoformat() if order.valid_from else None,
        }
        return Response(OrderStatusResponseSerializer(payload).data, status=200)


@extend_schema(
    tags=["Payments"],
    summary="Webhook callback от TBC/BOG",
    request=TbcCallbackSerializer,
    responses={200: OpenApiResponse(description="OK")},
)
class PaymentWebhookAPIView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request, provider):
        if getattr(settings, "PAYMENTS_MODE", "stub") == "stub":
            return Response({"ok": True}, status=200)

        if provider == "tbc":
            return self._handle_tbc(request)
        if provider == "bog":
            return self._handle_bog(request)
        return Response({"error": {"code": "provider_not_implemented"}}, status=404)

    def _handle_tbc(self, request):
        serializer = TbcCallbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        pay_id = serializer.validated_data["PaymentId"]

        payment = Payment.objects.filter(provider=PaymentProvider.TBC, provider_transaction_id=pay_id).select_related(
            "order"
        ).first()
        if not payment:
            return Response({"ok": True}, status=200)

        client_ip = get_client_ip(request)
        allowlist = set((getattr(settings, "PAYMENTS_TBC_CALLBACK_IP_ALLOWLIST", []) or []))
        # Пустой allowlist: в fail-closed (prod) — отклоняем (мисконфиг), иначе принимаем (dev/sandbox).
        if allowlist:
            ip_allowed = client_ip in allowlist
        else:
            ip_allowed = not settings.PAYMENTS_WEBHOOK_FAIL_CLOSED

        PaymentLog.objects.create(
            payment=payment,
            direction=PaymentLogDirection.INBOUND,
            event="provider_webhook",
            http_status=None,
            payload=request.data if isinstance(request.data, dict) else {"raw": str(request.data)},
            headers={
                "User-Agent": request.META.get("HTTP_USER_AGENT", ""),
                "Content-Type": request.META.get("CONTENT_TYPE", ""),
            },
            meta={"ip": client_ip, "ip_allowed": ip_allowed},
        )

        if not ip_allowed:
            logger.warning(
                "payments_webhook_rejected_ip: provider=tbc ip=%s payment=%s allowlist=%s",
                client_ip, payment.id, bool(allowlist),
            )
            code = "ip_not_allowed" if allowlist else "webhook_not_configured"
            return Response({"error": {"code": code}}, status=403)

        provider_client = build_tbc_provider()
        try:
            details = provider_client.fetch_details(provider_transaction_id=pay_id)
        except Exception:
            logger.exception("payments_webhook_fetch_details_failed: provider=tbc payment=%s", payment.id)
            return Response({"ok": True}, status=200)
        PaymentLog.objects.create(
            payment=payment,
            direction=PaymentLogDirection.OUTBOUND,
            event="provider_fetch_details",
            http_status=200,
            payload=details.raw,
            headers={},
            meta={"status": details.status},
        )

        status_raw = (details.status or "").lower()

        # Доп. проверка целостности: сумма/валюта должны совпадать с order.
        try:
            if not _amount_currency_ok(details, payment):
                _mark_order_payment_failed(payment, details.raw)
                return Response({"ok": True}, status=200)
        except Exception:
            logger.exception("payments_webhook_amount_currency_check_failed: payment=%s", payment.id)
            return Response({"ok": True}, status=200)

        if status_raw in {"succeeded"}:
            _finalize_paid_order(payment.order_id)
            Payment.objects.filter(id=payment.id).update(
                status=PaymentStatus.SUCCEEDED,
                provider_payload=details.raw,
            )
            return Response({"ok": True}, status=200)

        if status_raw in {"failed"}:
            Order.objects.filter(id=payment.order_id).exclude(status=OrderStatus.PAID).update(status=OrderStatus.FAILED)
            Payment.objects.filter(id=payment.id).exclude(status=PaymentStatus.SUCCEEDED).update(
                status=PaymentStatus.FAILED,
                provider_payload=details.raw,
            )
            return Response({"ok": True}, status=200)

        if status_raw in {"expired", "cancelled", "canceled"}:
            Order.objects.filter(id=payment.order_id).exclude(status=OrderStatus.PAID).update(status=OrderStatus.CANCELLED)
            Payment.objects.filter(id=payment.id).exclude(status=PaymentStatus.SUCCEEDED).update(
                status=PaymentStatus.CANCELLED,
                provider_payload=details.raw,
            )
            return Response({"ok": True}, status=200)

        # Other statuses: WaitingConfirm, Created, etc.
        return Response({"ok": True}, status=200)

    def _handle_bog(self, request):
        # Сырое тело читаем ДО обращения к request.data — иначе доступ к request.body
        # после парсинга стрима бросает RawPostDataException. Нужно для HMAC-подписи BOG.
        raw_body = request.body
        serializer = BogCallbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        bog_status = data["status"]
        # shop_order_id — это наш payment.id (external_order_id при создании заказа)
        shop_order_id = data["shop_order_id"]
        # order_id — внутренний ID BOG (= provider_transaction_id)
        bog_order_id = data["order_id"]

        payment = Payment.objects.filter(
            provider=PaymentProvider.BOG, id=shop_order_id
        ).select_related("order").first()
        if not payment:
            return Response({"ok": True}, status=200)

        # Fail-closed: без секрета в production не принимаем колбэк (иначе подпись не проверяется).
        if not (getattr(settings, "PAYMENTS_BOG", {}) or {}).get("WEBHOOK_SECRET") and settings.PAYMENTS_WEBHOOK_FAIL_CLOSED:
            logger.error("payments_webhook_not_configured: provider=bog payment=%s", payment.id)
            return Response({"error": {"code": "webhook_not_configured"}}, status=403)

        # Верифицируем HMAC-SHA256 подпись (заголовок Hash)
        bog_provider = build_bog_provider()
        signature_header = request.META.get("HTTP_HASH", "")
        signature_valid = bog_provider.verify_webhook_signature(raw_body, signature_header)

        client_ip = get_client_ip(request)
        payload_dict = request.data.dict() if hasattr(request.data, "dict") else dict(request.data)

        PaymentLog.objects.create(
            payment=payment,
            direction=PaymentLogDirection.INBOUND,
            event="provider_webhook",
            http_status=None,
            payload=payload_dict,
            headers={
                "User-Agent": request.META.get("HTTP_USER_AGENT", ""),
                "Content-Type": request.META.get("CONTENT_TYPE", ""),
                "Hash": signature_header,
            },
            meta={"ip": client_ip, "signature_valid": signature_valid},
        )

        if not signature_valid:
            logger.warning("payments_webhook_rejected_signature: provider=bog payment=%s", payment.id)
            return Response({"error": {"code": "invalid_signature"}}, status=403)

        bog_status_lower = bog_status.lower()

        if bog_status_lower == "success":
            # Сверка суммы/валюты через server-to-server receipt (как в TBC) — до выпуска сертификата.
            try:
                details = bog_provider.fetch_details(provider_transaction_id=bog_order_id)
            except Exception:
                logger.exception("payments_webhook_fetch_details_failed: provider=bog payment=%s", payment.id)
                return Response({"ok": True}, status=200)
            try:
                if not _amount_currency_ok(details, payment):
                    _mark_order_payment_failed(payment, payload_dict)
                    return Response({"ok": True}, status=200)
            except Exception:
                logger.exception("payments_webhook_amount_currency_check_failed: payment=%s", payment.id)
                return Response({"ok": True}, status=200)

            _finalize_paid_order(payment.order_id)
            Payment.objects.filter(id=payment.id).update(
                status=PaymentStatus.SUCCEEDED,
                provider_transaction_id=bog_order_id,
                provider_payload=payload_dict,
            )
            return Response({"ok": True}, status=200)

        if bog_status_lower == "error":
            Order.objects.filter(id=payment.order_id).exclude(status=OrderStatus.PAID).update(status=OrderStatus.FAILED)
            Payment.objects.filter(id=payment.id).exclude(status=PaymentStatus.SUCCEEDED).update(
                status=PaymentStatus.FAILED,
                provider_transaction_id=bog_order_id,
                provider_payload=payload_dict,
            )
            return Response({"ok": True}, status=200)

        # in_progress — платёж ещё не завершён, ждём следующего webhook
        return Response({"ok": True}, status=200)


@extend_schema(
    tags=["Payments"],
    summary="Sandbox: резолв платежа (dev/e2e)",
    request=SandboxResolveRequestSerializer,
    responses={
        200: OrderStatusResponseSerializer,
        404: OpenApiResponse(description="Недоступно вне sandbox-режима"),
    },
)
class SandboxResolveAPIView(APIView):
    """Симулирует исход оплаты в sandbox-режиме (заменяет реальный webhook банка).

    Доступен только при PAYMENTS_PROVIDER=sandbox (в production запрещён fail-fast'ом
    в settings). Вне sandbox — 404. Переиспользует общую финализацию заказа.
    """

    authentication_classes = []
    permission_classes = []

    def post(self, request):
        if getattr(settings, "PAYMENTS_PROVIDER", "") != "sandbox":
            return Response({"error": {"code": "not_found"}}, status=404)

        serializer = SandboxResolveRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order_id = serializer.validated_data["order_id"]
        outcome = serializer.validated_data["outcome"]

        order = Order.objects.filter(id=order_id).select_related("certificate").first()
        if not order:
            return Response({"error": {"code": "order_not_found"}}, status=404)
        payment = order.payments.order_by("-created_at").first()

        if outcome == "success":
            order = _finalize_paid_order(order.id)
            if payment:
                Payment.objects.filter(id=payment.id).update(
                    status=PaymentStatus.SUCCEEDED, provider_payload={"mode": "sandbox"}
                )
        elif outcome == "failure":
            Order.objects.filter(id=order.id).exclude(status=OrderStatus.PAID).update(status=OrderStatus.FAILED)
            if payment:
                Payment.objects.filter(id=payment.id).exclude(status=PaymentStatus.SUCCEEDED).update(
                    status=PaymentStatus.FAILED, provider_payload={"mode": "sandbox"}
                )
        else:  # cancel
            Order.objects.filter(id=order.id).exclude(status=OrderStatus.PAID).update(status=OrderStatus.CANCELLED)
            if payment:
                Payment.objects.filter(id=payment.id).exclude(status=PaymentStatus.SUCCEEDED).update(
                    status=PaymentStatus.CANCELLED, provider_payload={"mode": "sandbox"}
                )

        order.refresh_from_db()
        payload = {
            "order_id": str(order.id),
            "status": order.status,
            "certificate_public_id": str(order.certificate.public_id) if order.certificate_id else None,
            "valid_from": order.valid_from.isoformat() if order.valid_from else None,
        }
        return Response(OrderStatusResponseSerializer(payload).data, status=200)


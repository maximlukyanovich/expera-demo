from datetime import date, datetime, time, timedelta
from decimal import Decimal
import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Prefetch, Sum
from django.http import Http404, HttpResponse
from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Experience, ExperienceOption
from catalog.pricing import compute_amount_gel
from catalog.utils import (
    experience_option_variant_snapshot,
    experience_short_description_i18n,
    experience_title_i18n,
    get_experience_cover_url,
    get_partner_snapshot,
    snapshot_person_count,
)
from certificates.models import (
    Certificate,
    CertificateActivation,
    CertificateActivationStatus,
    NoShowReason,
    PartnerAccessToken,
    PartnerActivationEventLog,
)
from certificates.serializers import (
    CertificateActivationSerializer,
    CertificatePurchaseRequestSerializer,
    CertificatePurchaseResponseSerializer,
    CertificateSelectExperienceRequestSerializer,
    CertificateSerializer,
    NoShowReasonSerializer,
    PartnerActivationSummarySerializer,
    PartnerConfirmBookingRequestSerializer,
    PartnerDeclineBookingRequestSerializer,
    PartnerLookupRequestSerializer,
    PartnerLookupResponseSerializer,
    PartnerNoShowRequestSerializer,
    PartnerRescheduleBookingRequestSerializer,
)
from certificates.permissions import PartnerActivationTokenPermission
from certificates.throttles import (
    LegacyRedeemRateThrottle,
    PartnerActionRateThrottle,
    PartnerLookupRateThrottle,
)
from certificates.tasks import (
    enqueue_ops_activation_event,
    enqueue_ops_certificate_purchased,
    send_certificate_copy_to_buyer,
    send_certificate_to_recipient,
)
from certificates.utils import compute_certificate_expires_at
from gifts_api.net import get_client_ip
from suggestions.services.captcha import enforce_captcha


CERTIFICATE_PDF_LOCALES = {"ru", "en", "ka"}


logger = logging.getLogger(__name__)


def redact_email(value: str) -> str:
    """Маскирует email для логов (не пишем PII)."""

    safe = (value or "").strip()
    if not safe or "@" not in safe:
        return ""
    _, domain = safe.split("@", 1)
    return f"***@{domain.strip().lower()}"


def is_certificate_not_yet_valid(certificate: Certificate) -> bool:
    valid_from = getattr(certificate, "valid_from", None)
    return bool(valid_from and timezone.now() < valid_from)


def get_action_meta(request) -> dict:
    return {
        "ip": get_client_ip(request),
        "ua": request.META.get("HTTP_USER_AGENT", "")[:512],
        "at": timezone.now().isoformat(),
    }


def log_partner_event(*, activation, action: str, result: str, request, details: dict | None = None):
    PartnerActivationEventLog.objects.create(
        activation=activation,
        action=action,
        result=result,
        ip=get_client_ip(request) or None,
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:512],
        details=details or {},
    )


def build_partner_tokenized_url(activation_id: str, raw_token: str) -> str:
    base_url = getattr(settings, "PARTNER_PORTAL_BASE_URL", "http://localhost:3000/ru").rstrip("/")
    return f"{base_url}/partner/activation/{activation_id}?token={raw_token}"


def get_activation_or_404(activation_id):
    return generics.get_object_or_404(
        CertificateActivation.objects.select_related(
            "certificate",
            "experience",
            "experience__city",
            "no_show_reason",
        ).prefetch_related("experience__media"),
        pk=activation_id,
    )


def ensure_state_or_idempotent(activation: CertificateActivation, valid_statuses: set[str], idempotent_status: str):
    if activation.status == idempotent_status:
        return "idempotent"
    if activation.status not in valid_statuses:
        raise ValueError("invalid_state")
    return "ok"


def notify_partner_about_activation(activation: CertificateActivation) -> None:
    if not getattr(settings, "PARTNER_EMAIL_NOTIFICATIONS", False):
        return

    partner = getattr(activation.experience, "partner", None)
    partner_email = (getattr(partner, "email", "") or "").strip()
    if not partner_email:
        return

    try:
        PartnerAccessToken.revoke_active_for_activation(activation)
        _, raw_token = PartnerAccessToken.issue_for_activation(activation)
        tokenized_url = build_partner_tokenized_url(str(activation.id), raw_token)
        send_mail(
            subject="Expera: новое бронирование, подтвердите по ссылке",
            message=(
                "Получено новое бронирование в Expera.\n\n"
                f"Ссылка для подтверждения: {tokenized_url}\n"
                f"Код бронирования: {activation.redemption_code}\n"
            ),
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@expera.local"),
            recipient_list=[partner_email],
            fail_silently=False,
        )
    except Exception:
        logger.exception(
            "Partner activation notification failed",
            extra={
                "activation_id": str(activation.id),
                "partner_email": partner_email,
            },
        )


@extend_schema(tags=["Certificates"], summary="Статус и данные сертификата")
class CertificateRetrieveAPIView(generics.RetrieveAPIView):
    serializer_class = CertificateSerializer
    lookup_field = "public_id"

    def get_queryset(self):
        return Certificate.objects.select_related(
            "gifted_experience",
            "selected_experience",
            "selected_experience_option",
        ).prefetch_related(
            Prefetch(
                "activations",
                queryset=(
                    CertificateActivation.objects
                    .select_related("experience", "experience__partner", "review")
                    .prefetch_related("experience__media")
                    .order_by("-activated_at")
                ),
            ),
            # Обложка услуги умеет падать на первое фото галереи, поэтому её
            # читают все три сериализатора ниже. Без префетча это запрос на
            # каждую услугу в сертификате и на каждую активацию.
            "gifted_experience__media",
            "selected_experience__media",
        )

    def get_object(self):
        # Сертификат доступен по секретной ссылке сразу,
        # но действия (выбор услуги/активация) ограничены до valid_from.
        return super().get_object()


@extend_schema(
    tags=["Certificates"],
    summary="Скачать PDF сертификата",
    responses={200: OpenApiResponse(description="application/pdf")},
)
class CertificatePdfAPIView(APIView):
    """GET /api/certificates/{public_id}/pdf/?locale=ru|en|ka

    PDF генерируется на сервере из backend-шаблона.
    Локаль берём из query param (UI: shareLocale), иначе из certificate.locale.
    """

    def get(self, request, public_id):
        certificate = generics.get_object_or_404(
            Certificate.objects.select_related(
                "gifted_experience",
                "selected_experience",
                "selected_experience_option",
            ),
            public_id=public_id,
        )

        requested_locale = (request.query_params.get("locale") or "").strip().lower() or certificate.locale
        safe_locale = requested_locale if requested_locale in CERTIFICATE_PDF_LOCALES else "ru"

        from certificates.pdf import render_certificate_pdf_for_ui

        pdf_bytes = render_certificate_pdf_for_ui(
            certificate=certificate,
            locale=safe_locale,
            base_url=getattr(settings, "PUBLIC_WEB_BASE_URL", "http://localhost:3000"),
        )

        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'inline; filename="expera-certificate-{certificate.public_id}-{safe_locale}.pdf"'
        )
        response["Cache-Control"] = "no-store, max-age=0"
        response["Pragma"] = "no-cache"
        return response


@extend_schema(
    tags=["Certificates"],
    summary="Выбрать услугу для следующей активации",
    request=CertificateSelectExperienceRequestSerializer,
    responses={
        200: CertificateSerializer,
        400: OpenApiResponse(description="Некорректный запрос"),
    },
)
class CertificateSelectExperienceAPIView(APIView):
    def post(self, request, public_id):
        certificate = generics.get_object_or_404(Certificate, public_id=public_id)

        # Voucher-mode: услуга зафиксирована при покупке и не может быть изменена.
        # Endpoint остаётся в коде и OpenAPI (обратимость флага), но при ON — no-op с ошибкой.
        if getattr(settings, "CERTIFICATE_VOUCHER_MODE", False):
            return Response(
                {
                    "error": {
                        "code": "voucher_mode_experience_locked",
                        "message": "Услуга ваучера зафиксирована при покупке и не может быть изменена.",
                    }
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        if certificate.refunded_at:
            return Response(
                {
                    "error": {
                        "code": "certificate_refunded",
                        "message": "Сертификат аннулирован (оформлен возврат средств).",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if is_certificate_not_yet_valid(certificate):
            return Response(
                {
                    "error": {
                        "code": "certificate_not_yet_valid",
                        "message": "Сертификат начнёт действовать позже.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = CertificateSelectExperienceRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        experience = generics.get_object_or_404(
            Experience,
            slug=serializer.validated_data["experience_slug"],
            is_active=True,
        )

        experience_option_id = serializer.validated_data.get("experience_option_id")
        experience_option = None
        if experience_option_id:
            experience_option = generics.get_object_or_404(
                ExperienceOption,
                id=experience_option_id,
                experience=experience,
                is_available=True,
            )

        # Цена новой услуги фиксируется в момент выбора (option-цена приоритетнее).
        # Через compute_amount_gel, а не напрямую: иначе во время акции получатель
        # зафиксировал бы недисконтированную цену — она уходит в locked_price_gel.
        selected_price = compute_amount_gel(experience, experience_option)

        # Guard (defense-in-depth; фронт тоже дизейблит over-budget): нельзя выбрать
        # услугу дороже доступного остатка. Дремлет в voucher-mode (селект залочен выше).
        pending_sum = (
            certificate.activations
            .filter(status__in=[
                CertificateActivationStatus.ACTIVATED,
                CertificateActivationStatus.BOOKING_CONFIRMED,
            ])
            .aggregate(total=Sum("locked_price_gel"))
            .get("total")
            or Decimal("0.00")
        )
        available_for_selection = certificate.balance_gel - pending_sum
        if selected_price > available_for_selection:
            return Response(
                {
                    "error": {
                        "code": "selected_experience_over_balance",
                        "message": "Стоимость услуги превышает доступный остаток сертификата.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        certificate.selected_experience = experience
        certificate.selected_experience_option = experience_option
        certificate.selected_experience_price_gel = selected_price

        # Обновляем snapshot выбранной услуги: PDF/письма не должны зависеть от live-правок услуги.
        certificate.selected_experience_title_i18n = experience_title_i18n(experience)
        certificate.selected_experience_short_description_i18n = experience_short_description_i18n(experience)
        certificate.selected_experience_cover_image_url = get_experience_cover_url(experience)
        certificate.selected_experience_person_count = snapshot_person_count(experience_option)
        certificate.selected_experience_variant_snapshot = experience_option_variant_snapshot(experience_option)
        certificate.save(
            update_fields=[
                "selected_experience",
                "selected_experience_option",
                "selected_experience_price_gel",
                "selected_experience_title_i18n",
                "selected_experience_short_description_i18n",
                "selected_experience_cover_image_url",
                "selected_experience_person_count",
                "selected_experience_variant_snapshot",
                "updated_at",
            ]
        )

        return Response(CertificateSerializer(certificate).data)


@extend_schema(
    tags=["Certificates"],
    summary="Активировать сертификат с выбранной услугой",
    request=None,
    responses={
        201: CertificateActivationSerializer,
        400: OpenApiResponse(description="Нельзя активировать"),
    },
)
class CertificateActivateAPIView(generics.GenericAPIView):
    serializer_class = CertificateActivationSerializer

    def post(self, request, public_id):
        voucher_mode = getattr(settings, "CERTIFICATE_VOUCHER_MODE", False)
        certificate = generics.get_object_or_404(
            Certificate.objects.select_related("selected_experience"),
            public_id=public_id,
        )

        if certificate.refunded_at:
            return Response(
                {
                    "error": {
                        "code": "certificate_refunded",
                        "message": "Сертификат аннулирован (оформлен возврат средств).",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if is_certificate_not_yet_valid(certificate):
            return Response(
                {
                    "error": {
                        "code": "certificate_not_yet_valid",
                        "message": "Сертификат начнёт действовать позже.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if certificate.is_expired:
            return Response(
                {
                    "error": {
                        "code": "certificate_expired",
                        "message": "Сертификат истёк.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Voucher-mode: ваучер одноразовый — после терминальной активации (redeemed/no_show)
        # повторная активация запрещена. Явный guard, не полагаемся только на пустой
        # selected_experience (который обнуляется при погашении).
        if voucher_mode and certificate.activations.filter(
            status__in=[
                CertificateActivationStatus.REDEEMED,
                CertificateActivationStatus.NO_SHOW,
            ]
        ).exists():
            return Response(
                {
                    "error": {
                        "code": "voucher_mode_already_used",
                        "message": "Ваучер уже использован и не может быть активирован повторно.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if certificate.selected_experience is None:
            return Response(
                {
                    "error": {
                        "code": "experience_not_selected",
                        "message": "Сначала выберите услугу, затем активируйте сертификат.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        experience = certificate.selected_experience
        experience_option = certificate.selected_experience_option
        if not experience.is_active:
            return Response(
                {
                    "error": {
                        "code": "experience_not_available",
                        "message": "Выбранная услуга сейчас недоступна.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        has_pending_activation = certificate.activations.filter(
            status__in=[
                CertificateActivationStatus.ACTIVATED,
                CertificateActivationStatus.BOOKING_CONFIRMED,
            ]
        ).exists()
        if has_pending_activation:
            return Response(
                {
                    "error": {
                        "code": "activation_in_progress",
                        "message": "Сначала завершите текущую активацию, затем активируйте следующую.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        is_first_activation = not certificate.activations.exists()
        # В voucher-mode услуга зафиксирована (selected == gifted), замены нет —
        # ветку замены подаренной услуги пропускаем, gifted_experience_was_replaced остаётся False.
        if not voucher_mode and is_first_activation and certificate.gifted_experience_id is not None:
            is_replacement = experience.id != certificate.gifted_experience_id

            if certificate.gifted_experience_was_replaced and is_replacement:
                return Response(
                    {
                        "error": {
                            "code": "gifted_experience_already_replaced",
                            "message": "Подаренную услугу можно заменить только один раз.",
                        }
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if is_replacement and not certificate.gifted_experience_was_replaced:
                certificate.gifted_experience_was_replaced = True

        if experience_option:
            if experience_option.experience_id != experience.id or not experience_option.is_available:
                return Response(
                    {
                        "error": {
                            "code": "experience_option_not_available",
                            "message": "Выбранный вариант недоступен.",
                        }
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # Цена активации = зафиксированная при ВЫБОРЕ услуги цена (не live-цена).
        # Инвариант флаго-независим: рост цены партнёром не блокирует выбранную/
        # подаренную услугу. Fallback — только для legacy-сертификатов без снапшота
        # (после бэкфилла 0031 их в проде нет): прежняя логика voucher → номинал,
        # иначе live-цена — для полной обратной совместимости.
        if certificate.selected_experience_price_gel is not None:
            price: Decimal = certificate.selected_experience_price_gel
        elif voucher_mode:
            price = certificate.balance_gel
        else:
            price = experience_option.price_gel if experience_option else experience.price_gel

        pending_sum = (
            certificate.activations
            .filter(
                status__in=[
                    CertificateActivationStatus.ACTIVATED,
                    CertificateActivationStatus.BOOKING_CONFIRMED,
                ]
            )
            .aggregate(total=Sum("locked_price_gel"))
            .get("total")
            or Decimal("0.00")
        )
        available_for_activation = certificate.balance_gel - pending_sum
        if available_for_activation < price:
            return Response(
                {
                    "error": {
                        "code": "insufficient_balance",
                        "message": "Недостаточно доступного остатка для активации выбранной услуги.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        activation = CertificateActivation.objects.create(
            certificate=certificate,
            experience=experience,
            experience_option=experience_option,
            locked_price_gel=price,
            # Снапшот сертификата, а не живая опция: между покупкой и активацией
            # партнёр мог переименовать формат, а оказать он должен проданное.
            variant_snapshot=(
                certificate.selected_experience_variant_snapshot
                or experience_option_variant_snapshot(experience_option)
            ),
        )

        certificate.selected_experience = None
        certificate.selected_experience_option = None
        certificate.selected_experience_price_gel = None
        update_fields = [
            "selected_experience",
            "selected_experience_option",
            "selected_experience_price_gel",
            "updated_at",
        ]
        if not voucher_mode and is_first_activation and certificate.gifted_experience_id is not None:
            update_fields.append("gifted_experience_was_replaced")

        certificate.save(update_fields=update_fields)
        notify_partner_about_activation(activation)
        enqueue_ops_activation_event(activation.id, "activated")

        return Response(
            self.get_serializer(activation).data,
            status=status.HTTP_201_CREATED,
        )


@extend_schema(
    tags=["Certificates"],
    summary="Погасить активацию по коду (legacy endpoint)",
    request=None,
    responses={
        200: CertificateActivationSerializer,
        400: OpenApiResponse(description="Некорректный запрос"),
        404: OpenApiResponse(description="Активация не найдена"),
    },
)
class CertificateActivationRedeemAPIView(generics.GenericAPIView):
    serializer_class = CertificateActivationSerializer
    throttle_classes = [LegacyRedeemRateThrottle]

    def post(self, request, redemption_code):
        # Legacy-эндпоинт без токена; по умолчанию ВЫКЛЮЧЕН (текущий флоу — токенизированный
        # партнёрский redeem). Включается флагом LEGACY_REDEEM_ENABLED.
        if not settings.LEGACY_REDEEM_ENABLED:
            raise Http404
        activation = generics.get_object_or_404(
            CertificateActivation.objects.select_related("certificate", "experience"),
            redemption_code=redemption_code,
        )

        if activation.status == CertificateActivationStatus.REDEEMED:
            return Response(self.get_serializer(activation).data, status=status.HTTP_200_OK)

        if activation.status in {
            CertificateActivationStatus.BOOKING_DECLINED,
            CertificateActivationStatus.CANCELLED,
            CertificateActivationStatus.NO_SHOW,
        }:
            return Response(
                {
                    "error": {
                        "code": "activation_invalid_state",
                        "message": "Эта активация не может быть погашена в текущем статусе.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        activation.mark_redeemed(meta=get_action_meta(request))
        return Response(self.get_serializer(activation).data, status=status.HTTP_200_OK)


@extend_schema(
    tags=["Partner"],
    summary="Lookup по redemption_code для партнёра",
    request=PartnerLookupRequestSerializer,
    responses={
        200: PartnerLookupResponseSerializer,
        400: OpenApiResponse(description="Некорректный код или состояние"),
        429: OpenApiResponse(description="Rate limit"),
    },
)
class PartnerRedemptionLookupAPIView(generics.GenericAPIView):
    serializer_class = PartnerLookupRequestSerializer
    throttle_classes = [PartnerLookupRateThrottle]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        redemption_code = serializer.validated_data["redemption_code"].strip()
        activation = CertificateActivation.objects.select_related(
            "certificate",
            "experience",
            "experience__city",
        ).filter(redemption_code=redemption_code).first()

        if activation is None:
            log_partner_event(
                activation=None,
                action="lookup",
                result="invalid_code",
                request=request,
                details={"redemption_code": redemption_code},
            )
            return Response(
                {
                    "error": {
                        "code": "invalid_code",
                        "message": "Код не найден.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if activation.certificate.is_expired:
            log_partner_event(activation=activation, action="lookup", result="expired", request=request)
            return Response(
                {
                    "error": {
                        "code": "expired",
                        "message": "Срок действия сертификата истёк.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if activation.status in {
            CertificateActivationStatus.REDEEMED,
            CertificateActivationStatus.NO_SHOW,
        }:
            log_partner_event(activation=activation, action="lookup", result="already_finalized", request=request)
            return Response(
                {
                    "error": {
                        "code": "already_redeemed",
                        "message": "Эта активация уже завершена.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        PartnerAccessToken.revoke_active_for_activation(activation)
        _, raw_token = PartnerAccessToken.issue_for_activation(activation)
        tokenized_url = build_partner_tokenized_url(str(activation.id), raw_token)

        payload = PartnerLookupResponseSerializer(
            activation,
            context={"tokenized_url": tokenized_url},
        ).data

        log_partner_event(activation=activation, action="lookup", result="success", request=request)
        return Response(payload, status=status.HTTP_200_OK)


class PartnerActivationTokenRequiredAPIView(generics.GenericAPIView):
    throttle_classes = [PartnerActionRateThrottle]
    permission_classes = [PartnerActivationTokenPermission]

    def initial(self, request, *args, **kwargs):
        activation_id = kwargs.get("activation_id")
        self.activation = get_activation_or_404(activation_id)
        super().initial(request, *args, **kwargs)

    def get_activation(self):
        return self.activation


@extend_schema(
    tags=["Partner"],
    summary="Детали partner активации по токену",
    responses={
        200: PartnerActivationSummarySerializer,
        403: OpenApiResponse(description="Невалидный токен"),
    },
)
class PartnerActivationDetailAPIView(PartnerActivationTokenRequiredAPIView):
    serializer_class = PartnerActivationSummarySerializer

    def get(self, request, activation_id):
        activation = self.get_activation()
        return Response(self.get_serializer(activation).data, status=status.HTTP_200_OK)


@extend_schema(tags=["Partner"], summary="Подтвердить бронирование", request=PartnerConfirmBookingRequestSerializer, responses={200: PartnerActivationSummarySerializer})
class PartnerConfirmBookingAPIView(PartnerActivationTokenRequiredAPIView):
    serializer_class = PartnerActivationSummarySerializer

    def post(self, request, activation_id):
        activation = self.get_activation()

        payload_serializer = PartnerConfirmBookingRequestSerializer(data=request.data)
        payload_serializer.is_valid(raise_exception=True)
        booking_date = payload_serializer.validated_data.get("booking_date")

        try:
            outcome = ensure_state_or_idempotent(
                activation,
                valid_statuses={CertificateActivationStatus.ACTIVATED},
                idempotent_status=CertificateActivationStatus.BOOKING_CONFIRMED,
            )
            if outcome == "ok":
                activation.mark_booking_confirmed(
                    meta=get_action_meta(request),
                    booking_date=booking_date,
                )
            activation.refresh_from_db()
            log_partner_event(activation=activation, action="confirm_booking", result=outcome, request=request)
            return Response(self.get_serializer(activation).data, status=200)
        except ValueError:
            log_partner_event(activation=activation, action="confirm_booking", result="invalid_state", request=request)
            return Response({"error": {"code": "invalid_state", "message": "Недопустимый переход статуса."}}, status=400)


@extend_schema(tags=["Partner"], summary="Изменить дату бронирования", request=PartnerRescheduleBookingRequestSerializer, responses={200: PartnerActivationSummarySerializer})
class PartnerRescheduleBookingAPIView(PartnerActivationTokenRequiredAPIView):
    serializer_class = PartnerActivationSummarySerializer

    def post(self, request, activation_id):
        activation = self.get_activation()

        payload_serializer = PartnerRescheduleBookingRequestSerializer(data=request.data)
        payload_serializer.is_valid(raise_exception=True)
        booking_date = payload_serializer.validated_data["booking_date"]

        try:
            activation.mark_booking_rescheduled(
                booking_date=booking_date,
                meta=get_action_meta(request),
            )
            activation.refresh_from_db()
            log_partner_event(activation=activation, action="reschedule_booking", result="ok", request=request)
            return Response(self.get_serializer(activation).data, status=200)
        except ValueError:
            log_partner_event(activation=activation, action="reschedule_booking", result="invalid_state", request=request)
            return Response({"error": {"code": "invalid_state", "message": "Недопустимый переход статуса."}}, status=400)


@extend_schema(
    tags=["Partner"],
    summary="Отклонить бронирование",
    request=PartnerDeclineBookingRequestSerializer,
    responses={200: PartnerActivationSummarySerializer},
)
class PartnerDeclineBookingAPIView(PartnerActivationTokenRequiredAPIView):
    serializer_class = PartnerActivationSummarySerializer

    def post(self, request, activation_id):
        activation = self.get_activation()

        serializer = PartnerDeclineBookingRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            outcome = ensure_state_or_idempotent(
                activation,
                valid_statuses={CertificateActivationStatus.ACTIVATED},
                idempotent_status=CertificateActivationStatus.BOOKING_DECLINED,
            )
            if outcome == "ok":
                activation.mark_booking_declined(
                    reason=(serializer.validated_data.get("reason") or "").strip(),
                    meta=get_action_meta(request),
                )
            activation.refresh_from_db()
            log_partner_event(activation=activation, action="decline_booking", result=outcome, request=request)
            return Response(self.get_serializer(activation).data, status=200)
        except ValueError:
            log_partner_event(activation=activation, action="decline_booking", result="invalid_state", request=request)
            return Response({"error": {"code": "invalid_state", "message": "Недопустимый переход статуса."}}, status=400)


@extend_schema(tags=["Partner"], summary="Подтвердить оказание услуги", responses={200: PartnerActivationSummarySerializer})
class PartnerRedeemAPIView(PartnerActivationTokenRequiredAPIView):
    serializer_class = PartnerActivationSummarySerializer

    def post(self, request, activation_id):
        activation = self.get_activation()

        try:
            outcome = ensure_state_or_idempotent(
                activation,
                valid_statuses={CertificateActivationStatus.BOOKING_CONFIRMED},
                idempotent_status=CertificateActivationStatus.REDEEMED,
            )
            if outcome == "ok":
                activation.mark_redeemed(meta=get_action_meta(request))
            activation.refresh_from_db()
            log_partner_event(activation=activation, action="redeem", result=outcome, request=request)
            return Response(self.get_serializer(activation).data, status=200)
        except ValueError:
            log_partner_event(activation=activation, action="redeem", result="invalid_state", request=request)
            return Response({"error": {"code": "invalid_state", "message": "Недопустимый переход статуса."}}, status=400)


@extend_schema(
    tags=["Partner"],
    summary="Отметить no-show",
    request=PartnerNoShowRequestSerializer,
    responses={200: PartnerActivationSummarySerializer},
)
class PartnerNoShowAPIView(PartnerActivationTokenRequiredAPIView):
    serializer_class = PartnerActivationSummarySerializer

    def post(self, request, activation_id):
        activation = self.get_activation()

        serializer = PartnerNoShowRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            outcome = ensure_state_or_idempotent(
                activation,
                valid_statuses={CertificateActivationStatus.BOOKING_CONFIRMED},
                idempotent_status=CertificateActivationStatus.NO_SHOW,
            )
            if outcome == "ok":
                activation.mark_no_show(
                    reason=serializer.validated_data["reason"],
                    comment=serializer.validated_data.get("comment", ""),
                    meta=get_action_meta(request),
                )
            activation.refresh_from_db()
            log_partner_event(activation=activation, action="no_show", result=outcome, request=request)
            return Response(self.get_serializer(activation).data, status=200)
        except ValueError:
            log_partner_event(activation=activation, action="no_show", result="invalid_state", request=request)
            return Response({"error": {"code": "invalid_state", "message": "Недопустимый переход статуса."}}, status=400)


@extend_schema(tags=["Partner"], summary="Справочник активных причин no-show")
class PartnerNoShowReasonListAPIView(generics.ListAPIView):
    serializer_class = NoShowReasonSerializer
    queryset = NoShowReason.objects.filter(is_active=True).order_by("sort_order", "code")


@extend_schema(
    tags=["Certificates"],
    summary="Покупка сертификата (stub)",
    description=(
        "MVP-stub: создаёт сертификат без реальной оплаты. "
        "Платёжная интеграция будет добавлена позже. "
        "Отправка сертификата получателю планируется на valid_from через Celery (broker: Redis). "
        "Фактический email backend зависит от окружения и будет заменён/настроен при подключении провайдера."
    ),
    request=CertificatePurchaseRequestSerializer,
    responses={
        201: CertificatePurchaseResponseSerializer,
        400: OpenApiResponse(description="Ошибки валидации"),
        404: OpenApiResponse(description="Эндпоинт выключен: оплата идёт через провайдера"),
    },
)
class CertificatePurchaseAPIView(APIView):
    """POST /api/certificates/purchase/ — создаёт сертификат (stub без оплаты)."""

    def post(self, request):
        # Покупка без оплаты допустима только в stub-режиме и на демо-стенде
        # (там ею пользуется seed_demo). С подключённым провайдером сертификат
        # выпускается только после оплаты (payments), иначе этот эндпоинт
        # раздавал бы сертификаты бесплатно.
        if getattr(settings, "PAYMENTS_MODE", "stub") != "stub" and not getattr(settings, "DEMO_MODE", False):
            raise Http404
        serializer = CertificatePurchaseRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        captcha_response = enforce_captcha(
            data.get("captcha_token"),
            remote_ip=get_client_ip(request),
        )
        if captcha_response is not None:
            return captcha_response

        experience = data["experience"]
        option = data.get("option")
        buyer_email: str = data["buyer_email"]
        recipient_email: str = data.get("recipient_email") or buyer_email
        recipient_name: str = (data.get("recipient_name") or "").strip()
        sender_message: str = (data.get("sender_message") or "").strip()
        valid_from: datetime = data["valid_from"]
        locale: str = data.get("locale") or "ru"

        cover_url = get_experience_cover_url(experience)

        # Цена: из комбинации или базовой цены услуги, с учётом акции
        price = compute_amount_gel(experience, option)
        partner_snapshot = get_partner_snapshot(experience)

        with transaction.atomic():
            certificate = Certificate.objects.create(
                initial_amount_gel=price,
                balance_gel=price,
                valid_from=valid_from,
                expires_at=compute_certificate_expires_at(valid_from),
                locale=locale,
                gifted_experience=experience,
                selected_experience=experience,
                selected_experience_option=option,
                gifted_experience_person_count=snapshot_person_count(option),
                gifted_experience_variant_snapshot=experience_option_variant_snapshot(option),
                gifted_experience_title_i18n=experience_title_i18n(experience),
                gifted_experience_short_description_i18n=experience_short_description_i18n(experience),
                gifted_experience_cover_image_url=cover_url,

                # selected snapshot на старте == gifted snapshot
                selected_experience_person_count=snapshot_person_count(option),
                selected_experience_variant_snapshot=experience_option_variant_snapshot(option),
                selected_experience_title_i18n=experience_title_i18n(experience),
                selected_experience_short_description_i18n=experience_short_description_i18n(experience),
                selected_experience_cover_image_url=cover_url,
                # Цена услуги фиксируется в момент выбора = покупки.
                gifted_experience_price_gel=price,
                selected_experience_price_gel=price,
                partner_name=partner_snapshot["partner_name"],
                partner_legal_name=partner_snapshot["partner_legal_name"],
                partner_tax_id=partner_snapshot["partner_tax_id"],
                recipient_name=recipient_name,
                sender_message=sender_message,
                buyer_email=buyer_email,
                recipient_email=recipient_email,
            )

            def schedule_emails():
                valid_from = certificate.valid_from
                now = timezone.now()
                delay_seconds = int(max(0.0, (valid_from - now).total_seconds()))
                if delay_seconds == 0:
                    logger.info(
                        "certificate_email_schedule: immediate public_id=%s",
                        certificate.public_id,
                    )
                    send_certificate_to_recipient.delay(str(certificate.id), locale)
                else:
                    logger.info(
                        "certificate_email_schedule: countdown public_id=%s seconds=%s",
                        certificate.public_id,
                        delay_seconds,
                    )
                    send_certificate_to_recipient.apply_async(
                        args=[str(certificate.id), locale],
                        countdown=delay_seconds,
                    )

                if getattr(settings, "CERTIFICATE_SEND_BUYER_COPY", False):
                    send_certificate_copy_to_buyer.delay(str(certificate.id), locale)

                enqueue_ops_certificate_purchased(str(certificate.id), locale)

            transaction.on_commit(schedule_emails)

        # TODO: реальная отправка email подключается с провайдером
        logger.info(
            "certificate_purchased: public_id=%s experience=%s amount=%s buyer=%s recipient=%s",
            certificate.public_id,
            experience.slug,
            price,
            redact_email(buyer_email),
            redact_email(recipient_email),
        )

        response_data = CertificatePurchaseResponseSerializer({
            "public_id": certificate.public_id,
            "amount_gel": certificate.initial_amount_gel,
            "buyer_email": buyer_email,
            "recipient_email": recipient_email,
            "valid_from": certificate.valid_from,
            "expires_at": certificate.expires_at,
        }).data

        return Response(response_data, status=status.HTTP_201_CREATED)

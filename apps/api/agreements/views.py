"""API-views для подписания партнёрских соглашений.

Эндпоинты публичные (без auth). Авторизация — через token в URL.

Сценарии:
  - GET    /api/agreements/sign/<token>/             — данные для UI (prefill, текст в EN/RU, статус)
  - POST   /api/agreements/sign/<token>/preview/     — PDF-байты (без сохранения)
  - POST   /api/agreements/sign/<token>/sign/        — финализирует подпись, сохраняет PDF
  - GET    /api/agreements/sign/<token>/download/    — отдаёт сохранённый PDF
"""
from __future__ import annotations

import base64
import logging
import re
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponse
from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    AgreementLanguage,
    AgreementStatus,
    AgreementTemplate,
    OperatorProfile,
    PartnerAgreement,
    pretty_pdf_filename,
)
from .pdf import render_agreement_markdown, render_agreement_pdf
from .serializers import (
    AgreementDetailResponseSerializer,
    AgreementFormPayloadSerializer,
    AgreementSignRequestSerializer,
    AgreementSignResponseSerializer,
)
from .utils import get_client_ip, get_user_agent, log_agreement_event


logger = logging.getLogger(__name__)


_BASE64_PREFIX_RE = re.compile(r"^data:image/[a-zA-Z]+;base64,")


def _resolve_agreement_or_404(token: str, request) -> PartnerAgreement:
    """Находит соглашение по токену или возвращает 404 (с логированием).

    TTL токена ограничивает окно, в котором договор можно подписать. После
    подписания срок больше не применяется: ссылка остаётся рабочей и открывает
    signed-state с PDF (перевыпуск токена для подписанного запрещён, так что
    иначе доступ к документу терялся бы безвозвратно). Подписать по такой
    ссылке нельзя — preview/sign отдают 409 `already_signed`.
    """
    agreement = PartnerAgreement.resolve_token(token)
    if agreement is None or (agreement.is_expired and not agreement.is_signed):
        log_agreement_event(
            agreement=agreement,
            action="lookup",
            result="invalid_token" if agreement is None else "expired",
            request=request,
        )
        raise Http404("Agreement not found or expired")
    return agreement


def _decode_signature_base64(raw: str) -> bytes:
    """Принимает 'data:image/png;base64,...' или чистый base64. Возвращает байты PNG."""
    cleaned = (raw or "").strip()
    cleaned = _BASE64_PREFIX_RE.sub("", cleaned)
    return base64.b64decode(cleaned, validate=False)


def _absolute_pdf_url(request, agreement: PartnerAgreement) -> str:
    if not agreement.signed_pdf:
        return ""
    try:
        url = agreement.signed_pdf.url
    except Exception:
        return ""
    if url.startswith("http://") or url.startswith("https://"):
        return url
    return request.build_absolute_uri(url)


# ---------- GET detail ----------

@extend_schema(
    tags=["Partner Agreement"],
    summary="Данные соглашения для подписания",
    responses={
        200: AgreementDetailResponseSerializer,
        404: OpenApiResponse(description="Невалидный или истёкший токен"),
    },
)
class PartnerAgreementDetailAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, token: str):
        agreement = _resolve_agreement_or_404(token, request)
        operator = OperatorProfile.get_solo()

        # dd.mm.yyyy — численный формат, согласованный с PDF и сертификатами.
        date_str = (agreement.signed_at or timezone.now()).strftime("%d.%m.%Y")

        # Реальные значения для prefill формы (отдаются в payload как есть).
        partner_legal_name_resolved = (
            agreement.signed_partner_legal_name or agreement.partner_legal_name
        )
        partner_tax_id_resolved = agreement.signed_partner_tax_id or agreement.partner_tax_id
        partner_legal_address_resolved = (
            agreement.signed_partner_legal_address or agreement.partner_legal_address
        )
        partner_name_resolved = agreement.signed_partner_name or agreement.partner_name
        company_name_resolved = agreement.signed_company_name or agreement.company_name
        partner_position_resolved = (
            agreement.signed_partner_position or agreement.partner_position
        )

        # Для подписанного — финальные значения уже зафиксированы.
        # Для черновика — оставляем literal-маркеры `{{partner_name}}` и
        # `{{company_name}}`, которые фронт подставляет по мере ввода
        # (live preview без повторного запроса). Условный блок Django
        # `{% if company_name %}` сработает (строка-маркер truthy), так
        # что скобки `({{company_name}})` тоже окажутся в выводе — фронт
        # уберёт их, если companyName пустой.
        if agreement.is_signed:
            partner_legal_name_value = partner_legal_name_resolved
            partner_tax_id_value = partner_tax_id_resolved
            partner_name_value = partner_name_resolved
            company_name_value = company_name_resolved
            partner_position_value = partner_position_resolved
        else:
            partner_legal_name_value = "{{partner_legal_name}}"
            partner_tax_id_value = "{{partner_tax_id}}"
            partner_name_value = "{{partner_name}}"
            company_name_value = "{{company_name}}"
            partner_position_value = "{{partner_position}}"

        # Город из FK на catalog.City. Для рендера markdown — `title` (одно
        # поле в City; локализация для PDF делается через выбор title-варианта
        # оператором). Для payload — slug, чтобы frontend локализовал через
        # i18n (`catalog.city.<slug>` в `messages/{locale}.json`).
        city_obj = agreement.city
        city_title = city_obj.title if city_obj else ""
        city_slug = city_obj.slug if city_obj else ""

        def _render(template) -> str:
            if template is None:
                return ""
            return render_agreement_markdown(
                template,
                partner_name=partner_name_value,
                company_name=company_name_value,
                commission_percent=agreement.commission_percent,
                date_str=date_str,
                operator=operator,
                term_months=agreement.term_months,
                notice_period_days=agreement.notice_period_days,
                city=city_title,
                partner_position=partner_position_value,
                partner_legal_name=partner_legal_name_value,
                partner_tax_id=partner_tax_id_value,
            )

        # После signing берём текст из snapshot — он зафиксирован в момент
        # подписания и не меняется, даже если оператор позже отредактирует
        # шаблон. Для draft рендерим вживую (с literal-маркерами).
        if agreement.is_signed:
            content_en = agreement.snapshot_content or _render(agreement.template_en)
            content_ru = agreement.snapshot_content_ru or _render(agreement.template_ru)
            content_ka = agreement.snapshot_content_ka or _render(agreement.template_ka)
        else:
            content_en = _render(agreement.template_en)
            content_ru = _render(agreement.template_ru)
            content_ka = _render(agreement.template_ka)

        def _absolute_file_url(file_field) -> str:
            if not file_field:
                return ""
            try:
                raw_url = file_field.url
            except Exception:
                return ""
            if raw_url.startswith(("http://", "https://")):
                return raw_url
            return request.build_absolute_uri(raw_url)

        operator_signature_url = _absolute_file_url(operator.signature)
        partner_signature_url = (
            _absolute_file_url(agreement.signature_image) if agreement.is_signed else ""
        )

        payload = {
            "status": agreement.status,
            "partner_legal_name": partner_legal_name_resolved,
            "partner_tax_id": partner_tax_id_resolved,
            "partner_legal_address": partner_legal_address_resolved,
            "partner_name": partner_name_resolved,
            "company_name": company_name_resolved,
            "partner_position": partner_position_resolved,
            "email": agreement.signed_email or agreement.email,
            "commission_percent": agreement.commission_percent,
            # Блок подписей на странице — зеркало PDF, а тот всегда английский.
            "operator_legal_name": operator.localized("legal_name", "en"),
            "platform_name": operator.platform_name,
            "operator_email": operator.email,
            "operator_phone": operator.phone,
            "operator_tax_id": operator.tax_id or "",
            "operator_signature_url": operator_signature_url,
            "partner_signature_url": partner_signature_url,
            "content": {"en": content_en, "ru": content_ru, "ka": content_ka},
            # Шапка «город — дата»: дата = signed_at для подписанных, иначе now()
            # (на странице подписания партнёр видит «сегодня» в превью). Frontend
            # инжектирует эту строку сразу после первого <h1> в content — точно так
            # же, как pdf.py делает post-processing для PDF.
            # `header_city` — slug из catalog.City; фронт сам подставит
            # локализованное имя через `t('catalog.city.<slug>')`.
            "header_city": city_slug,
            "header_date": date_str,
            "signed_at": agreement.signed_at,
            "signed_pdf_url": _absolute_pdf_url(request, agreement) if agreement.is_signed else "",
        }

        log_agreement_event(agreement=agreement, action="viewed", result="success", request=request)
        return Response(AgreementDetailResponseSerializer(payload).data, status=200)


# ---------- POST preview ----------

@extend_schema(
    tags=["Partner Agreement"],
    summary="Превью PDF (без сохранения)",
    request=AgreementFormPayloadSerializer,
    responses={
        200: OpenApiResponse(description="PDF-bytes (application/pdf)"),
        404: OpenApiResponse(description="Невалидный или истёкший токен"),
        409: OpenApiResponse(description="Соглашение уже подписано"),
    },
)
class PartnerAgreementPreviewAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, token: str):
        agreement = _resolve_agreement_or_404(token, request)
        if agreement.is_signed:
            return Response({"error": {"code": "already_signed"}}, status=status.HTTP_409_CONFLICT)

        serializer = AgreementFormPayloadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            pdf_bytes = render_agreement_pdf(
                template=agreement.template_en,
                partner_name=data.get("partner_name", ""),
                company_name=data.get("company_name", ""),
                email=data.get("email", ""),
                commission_percent=data.get("commission_percent") or agreement.commission_percent,
                partner_signature_base64=data["signature_base64"],
                signed_at=None,
                term_months=agreement.term_months,
                notice_period_days=agreement.notice_period_days,
                city=agreement.city.title if agreement.city else "",
                partner_position=(
                    data.get("partner_position", "") or agreement.partner_position
                ),
                partner_legal_name=data["partner_legal_name"],
                partner_tax_id=data["partner_tax_id"],
            )
        except Exception:
            logger.exception("Failed to render agreement preview PDF")
            log_agreement_event(agreement=agreement, action="preview", result="error", request=request)
            return Response({"error": {"code": "pdf_error"}}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        log_agreement_event(agreement=agreement, action="preview", result="success", request=request)

        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = 'inline; filename="agreement-preview.pdf"'
        response["Cache-Control"] = "no-store"
        return response


# ---------- POST sign ----------

@extend_schema(
    tags=["Partner Agreement"],
    summary="Подписать соглашение",
    request=AgreementSignRequestSerializer,
    responses={
        200: AgreementSignResponseSerializer,
        404: OpenApiResponse(description="Невалидный или истёкший токен"),
        409: OpenApiResponse(description="Соглашение уже подписано"),
    },
)
class PartnerAgreementSignAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, token: str):
        agreement = _resolve_agreement_or_404(token, request)

        if agreement.is_signed:
            log_agreement_event(agreement=agreement, action="sign", result="already_signed", request=request)
            return Response({"error": {"code": "already_signed"}}, status=status.HTTP_409_CONFLICT)

        serializer = AgreementSignRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        operator = OperatorProfile.get_solo()
        now = timezone.now()
        signature_b64 = data["signature_base64"]

        # Snapshot текста с финальной датой (dd.mm.yyyy) — отдельно по каждому языку,
        # чтобы после signing UI не зависел от текущего шаблона: смена шаблона
        # оператором не должна менять текст уже подписанного договора.
        date_str = now.strftime("%d.%m.%Y")

        signing_city_title = agreement.city.title if agreement.city else ""
        signing_partner_position = (
            data.get("partner_position", "") or agreement.partner_position
        )
        signing_partner_name = data.get("partner_name", "")
        signing_partner_legal_name = data["partner_legal_name"]
        signing_partner_tax_id = data["partner_tax_id"]
        signing_partner_legal_address = data["partner_legal_address"].strip()

        def _snapshot(template) -> str:
            if template is None:
                return ""
            return render_agreement_markdown(
                template,
                partner_name=signing_partner_name,
                company_name=data.get("company_name", ""),
                commission_percent=data.get("commission_percent") or agreement.commission_percent,
                date_str=date_str,
                operator=operator,
                term_months=agreement.term_months,
                notice_period_days=agreement.notice_period_days,
                city=signing_city_title,
                partner_position=signing_partner_position,
                partner_legal_name=signing_partner_legal_name,
                partner_tax_id=signing_partner_tax_id,
            )

        snapshot = _snapshot(agreement.template_en)
        snapshot_ru = _snapshot(agreement.template_ru)
        snapshot_ka = _snapshot(agreement.template_ka)

        # Рендерим PDF до начала транзакции — если упадёт, ничего не сохранится.
        try:
            pdf_bytes = render_agreement_pdf(
                template=agreement.template_en,
                partner_name=signing_partner_name,
                company_name=data.get("company_name", ""),
                email=data.get("email", ""),
                commission_percent=data.get("commission_percent") or agreement.commission_percent,
                partner_signature_base64=signature_b64,
                signed_at=now,
                term_months=agreement.term_months,
                notice_period_days=agreement.notice_period_days,
                city=signing_city_title,
                partner_position=signing_partner_position,
                partner_legal_name=signing_partner_legal_name,
                partner_tax_id=signing_partner_tax_id,
            )
        except Exception:
            logger.exception("Failed to render signed agreement PDF")
            log_agreement_event(agreement=agreement, action="sign", result="pdf_error", request=request)
            return Response({"error": {"code": "pdf_error"}}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # Декодируем подпись в файл.
        try:
            signature_bytes = _decode_signature_base64(signature_b64)
            if not signature_bytes:
                raise ValueError("empty signature")
        except Exception:
            log_agreement_event(agreement=agreement, action="sign", result="invalid_signature", request=request)
            return Response(
                {"error": {"code": "invalid_signature", "message": "Подпись не распознана"}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if getattr(settings, "DEMO_MODE", False):
            # Демо-стенд: подписание посетителем не сохраняется — ни статус, ни подпись,
            # ни PDF, ни письмо. Ссылку открывают многие, и после рефреша каждый
            # снова видит черновик. Готовый PDF отдаём прямо в ответе, чтобы его
            # можно было скачать с подписанной в браузере страницы.
            log_agreement_event(agreement=agreement, action="sign", result="demo_not_persisted", request=request)
            # Имя файла — как у сохранённого договора. Поля подписания ставим только
            # на объект в памяти для pretty_pdf_filename; save() здесь не вызывается.
            agreement.signed_company_name = data.get("company_name", "")
            agreement.signed_partner_legal_name = signing_partner_legal_name
            agreement.signed_partner_name = signing_partner_name
            agreement.signed_at = now
            payload = {
                "status": "signed",
                "signed_at": now,
                "signed_pdf_url": "",
                "demo_pdf_base64": base64.b64encode(pdf_bytes).decode("ascii"),
                "demo_pdf_filename": pretty_pdf_filename(agreement),
            }
            return Response(AgreementSignResponseSerializer(payload).data, status=200)

        with transaction.atomic():
            agreement = PartnerAgreement.objects.select_for_update().get(pk=agreement.pk)
            if agreement.is_signed:
                log_agreement_event(agreement=agreement, action="sign", result="already_signed", request=request)
                return Response({"error": {"code": "already_signed"}}, status=status.HTTP_409_CONFLICT)

            agreement.signed_partner_legal_name = signing_partner_legal_name
            agreement.signed_partner_tax_id = signing_partner_tax_id
            agreement.signed_partner_legal_address = signing_partner_legal_address
            agreement.signed_partner_name = signing_partner_name
            agreement.signed_company_name = data.get("company_name", "")
            agreement.signed_partner_position = data.get("partner_position", "") or ""
            agreement.signed_email = data.get("email", "") or ""
            agreement.signed_at = now
            agreement.signed_ip = get_client_ip(request)
            agreement.signed_user_agent = get_user_agent(request)
            agreement.snapshot_content = snapshot
            agreement.snapshot_content_ru = snapshot_ru
            agreement.snapshot_content_ka = snapshot_ka
            agreement.status = AgreementStatus.SIGNED

            agreement.signature_image.save(
                f"{agreement.pk}.png",
                ContentFile(signature_bytes),
                save=False,
            )
            agreement.signed_pdf.save(
                f"{agreement.pk}.pdf",
                ContentFile(pdf_bytes),
                save=False,
            )

            agreement.save()

            if agreement.partner_id:
                from catalog.models import Partner

                # Юридический адрес, введённый партнёром при подписании, — источник
                # для блока «Данные продавца» на чекауте. Пишем в карточку партнёра:
                # партнёр вводит его сам, это самые свежие данные.
                if signing_partner_legal_address:
                    Partner.objects.filter(pk=agreement.partner_id).update(
                        legal_address=signing_partner_legal_address,
                    )

                # Email в карточке партнёра необязателен: оператор может завести
                # партнёра, не зная адреса. Если так и есть — сохраняем тот, что
                # партнёр указал при подписании. Уже заполненный не трогаем:
                # у оператора там может быть другой рабочий контакт, и фильтр
                # `email=""` отсекает перезапись без лишнего чтения строки.
                if agreement.signed_email:
                    Partner.objects.filter(pk=agreement.partner_id, email="").update(
                        email=agreement.signed_email,
                    )

        log_agreement_event(agreement=agreement, action="signed", result="success", request=request)

        # Триггерим отправку: партнёру (если указан email) + bcc на admin.
        # Если у партнёра email нет, всё равно ставим в очередь — таска
        # отправит копию админу как архив.
        try:
            from .tasks import send_signed_agreement_email
            send_signed_agreement_email.delay(str(agreement.pk))
        except Exception:
            logger.exception("Failed to enqueue agreement email")

        payload = {
            "status": "signed",
            "signed_at": agreement.signed_at,
            "signed_pdf_url": _absolute_pdf_url(request, agreement),
        }
        return Response(AgreementSignResponseSerializer(payload).data, status=200)


# ---------- GET download ----------

@extend_schema(
    tags=["Partner Agreement"],
    summary="Открыть/скачать подписанный PDF",
    description=(
        "По умолчанию отдаёт PDF с `Content-Disposition: inline` — открывается "
        "в браузере. С `?download=1` — `attachment` (скачивание)."
    ),
    responses={
        200: OpenApiResponse(description="PDF-bytes (application/pdf)"),
        404: OpenApiResponse(description="Невалидный токен или PDF ещё не сгенерирован"),
    },
)
class PartnerAgreementDownloadAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, token: str):
        agreement = _resolve_agreement_or_404(token, request)
        if not agreement.is_signed or not agreement.signed_pdf:
            raise Http404("PDF not available")

        try:
            file_obj = agreement.signed_pdf.open("rb")
        except Exception:
            logger.exception("Failed to open signed PDF")
            raise Http404("PDF not available")

        force_download = request.GET.get("download") == "1"
        action = "download" if force_download else "view"
        log_agreement_event(agreement=agreement, action=action, result="success", request=request)

        response = FileResponse(file_obj, content_type="application/pdf")
        filename = pretty_pdf_filename(agreement)
        disposition = "attachment" if force_download else "inline"
        response["Content-Disposition"] = f'{disposition}; filename="{filename}"'
        return response

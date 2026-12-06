import uuid
from datetime import timedelta
import logging

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from drf_spectacular.types import OpenApiTypes
from rest_framework import generics, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Category, City
from gifts_api.net import get_client_ip
from suggestions.models import (
    ContactRequest,
    ContactRequestType,
    Suggestion,
    SuggestionSource,
    SuggestionStatus,
    SuggestionVote,
)
from suggestions.serializers import (
    ContactSubmitSerializer,
    SuggestionListSerializer,
    SuggestionSubmitSerializer,
)
from suggestions.services.captcha import enforce_captcha
from suggestions.services.rate_limiter import DatabaseRateLimiter, RateLimitError
from suggestions.utils import hash_with_salt, normalize_title, resolve_interest_level


logger = logging.getLogger(__name__)


def split_multi_param(params, name: str) -> list[str]:
    values = []
    for item in params.getlist(name):
        values.extend([value.strip() for value in item.split(",") if value.strip()])
    return values


def split_ids_and_slugs(values: list[str]) -> tuple[list[uuid.UUID], list[str]]:
    ids: list[uuid.UUID] = []
    slugs: list[str] = []
    for value in values:
        try:
            ids.append(uuid.UUID(value))
        except ValueError:
            slugs.append(value)
    return ids, slugs


def get_or_create_anon_id(request) -> tuple[str, bool]:
    cookie_name = settings.SUGGESTIONS_ANON_COOKIE_NAME
    raw = request.COOKIES.get(cookie_name)
    if raw:
        try:
            uuid.UUID(raw)
            return raw, False
        except ValueError:
            pass

    return str(uuid.uuid4()), True


class SuggestionPagination(PageNumberPagination):
    page_size_query_param = "page_size"
    max_page_size = 24


@extend_schema(
    tags=["Suggestions"],
    summary="Список запросов пользователей",
    parameters=[
        OpenApiParameter(
            name="q",
            description="Поиск по названию и описанию",
            required=False,
            type=OpenApiTypes.STR,
        ),
        OpenApiParameter(
            name="city",
            description="Фильтр по городам (можно несколько)",
            required=False,
            type=OpenApiTypes.STR,
        ),
        OpenApiParameter(
            name="category",
            description="Фильтр по категориям (можно несколько)",
            required=False,
            type=OpenApiTypes.STR,
        ),
        OpenApiParameter(
            name="sort",
            description="Сортировка: trending | new",
            required=False,
            type=OpenApiTypes.STR,
        ),
        OpenApiParameter(
            name="status",
            description="Фильтр по статусу (new | review | planned | added | rejected)",
            required=False,
            type=OpenApiTypes.STR,
        ),
        OpenApiParameter(
            name="page_size",
            description="Размер страницы",
            required=False,
            type=OpenApiTypes.INT,
        ),
    ],
)
class SuggestionListAPIView(generics.ListAPIView):
    serializer_class = SuggestionListSerializer
    pagination_class = SuggestionPagination

    def get_queryset(self):
        now = timezone.now()
        window_days = settings.SUGGESTIONS_INTEREST_WINDOW_DAYS
        window_start = now - timedelta(days=window_days)

        queryset = (
            Suggestion.objects.filter(is_public=True)
            .select_related(
                "category",
                "city",
                "experience",
                "experience__city",
                "experience__primary_category",
            )
            .prefetch_related(
                "experience__subcategories__category",
                # Карточка услуги отдаётся полным сериализатором каталога, а он
                # читает и галерею (обложка умеет падать на первое фото), и отзывы
                # (рейтинг, счётчик). Без префетчей это запросы на каждое
                # предложение с привязанной услугой.
                "experience__media",
                "experience__reviews",
            )
            .annotate(
                recent_votes_count=Count(
                    "votes",
                    filter=Q(votes__created_at__gte=window_start),
                )
            )
        )

        status_value = (self.request.query_params.get("status") or "").strip().lower()
        if status_value and status_value in SuggestionStatus.values:
            queryset = queryset.filter(status=status_value)
        elif not status_value:
            queryset = queryset.exclude(status=SuggestionStatus.ADDED)

        query = (self.request.query_params.get("q") or "").strip()
        if query:
            normalized = normalize_title(query)
            queryset = queryset.filter(
                Q(title_normalized__icontains=normalized) | Q(description__icontains=query)
            )

        city_values = split_multi_param(self.request.query_params, "city")
        if city_values:
            city_ids, city_slugs = split_ids_and_slugs(city_values)
            city_filter = Q()
            if city_ids:
                city_filter |= Q(city__id__in=city_ids)
            if city_slugs:
                city_filter |= Q(city__slug__in=city_slugs)
            queryset = queryset.filter(city_filter)

        category_values = split_multi_param(self.request.query_params, "category")
        if category_values:
            category_ids, category_slugs = split_ids_and_slugs(category_values)
            category_filter = Q()
            if category_ids:
                category_filter |= Q(category__id__in=category_ids)
            if category_slugs:
                category_filter |= Q(category__slug__in=category_slugs)
            queryset = queryset.filter(category_filter)

        sort = (self.request.query_params.get("sort") or "new").lower()
        if sort == "trending":
            queryset = queryset.order_by("-recent_votes_count", "-created_at")
        else:
            queryset = queryset.order_by("-created_at")

        return queryset.distinct()


@extend_schema(
    tags=["Suggestions"],
    summary="Отметить интерес к предложению",
    request=None,
    responses={
        200: OpenApiResponse(description="Интерес учтён"),
        404: OpenApiResponse(description="Предложение не найдено"),
        429: OpenApiResponse(description="Лимит голосов превышен"),
    },
)
class SuggestionVoteAPIView(APIView):
    def post(self, request, pk):
        anon_id, is_new_cookie = get_or_create_anon_id(request)

        ip = get_client_ip(request)
        ua = request.META.get("HTTP_USER_AGENT", "")
        salt = settings.SUGGESTIONS_HASH_SALT
        ip_hash = hash_with_salt(ip, salt)
        ua_hash = hash_with_salt(ua, salt)

        now = timezone.now()
        vote_window_hours = settings.SUGGESTIONS_ANON_VOTE_WINDOW_HOURS
        vote_window_start = now - timedelta(hours=vote_window_hours)

        limiter = DatabaseRateLimiter(
            hourly_limit=settings.SUGGESTIONS_IP_RATE_LIMIT_HOURLY,
            daily_limit=settings.SUGGESTIONS_IP_RATE_LIMIT_DAILY,
        )

        with transaction.atomic():
            suggestion = generics.get_object_or_404(
                Suggestion.objects.select_for_update(),
                pk=pk,
                is_public=True,
            )

            has_recent_vote = SuggestionVote.objects.filter(
                suggestion=suggestion,
                anon_id=anon_id,
                created_at__gte=vote_window_start,
            ).exists()
            if has_recent_vote:
                response = Response(
                    {
                        "error": {
                            "code": "vote_already_exists",
                            "message": "Вы уже отмечали интерес к этому предложению за последние сутки.",
                        }
                    },
                    status=status.HTTP_429_TOO_MANY_REQUESTS,
                )
                if is_new_cookie:
                    response.set_cookie(
                        settings.SUGGESTIONS_ANON_COOKIE_NAME,
                        anon_id,
                        max_age=settings.SUGGESTIONS_ANON_COOKIE_MAX_AGE,
                        httponly=True,
                        samesite="Lax",
                        secure=settings.SUGGESTIONS_ANON_COOKIE_SECURE,
                    )
                return response

            try:
                limiter.check_ip_limits(ip_hash, now=now)
            except RateLimitError as exc:
                response = Response(
                    {
                        "error": {
                            "code": exc.code,
                            "message": exc.message,
                        }
                    },
                    status=status.HTTP_429_TOO_MANY_REQUESTS,
                )
                if is_new_cookie:
                    response.set_cookie(
                        settings.SUGGESTIONS_ANON_COOKIE_NAME,
                        anon_id,
                        max_age=settings.SUGGESTIONS_ANON_COOKIE_MAX_AGE,
                        httponly=True,
                        samesite="Lax",
                        secure=settings.SUGGESTIONS_ANON_COOKIE_SECURE,
                    )
                return response

            SuggestionVote.objects.create(
                suggestion=suggestion,
                anon_id=anon_id,
                ip_hash=ip_hash,
                ua_hash=ua_hash,
            )

        interest_window_start = now - timedelta(days=settings.SUGGESTIONS_INTEREST_WINDOW_DAYS)
        votes_count = SuggestionVote.objects.filter(
            suggestion_id=pk,
            created_at__gte=interest_window_start,
        ).count()
        interest_level = resolve_interest_level(
            votes_count,
            settings.SUGGESTIONS_INTEREST_THRESHOLDS,
        )

        response = Response(
            {
                "success": True,
                "interest_level": interest_level,
            },
            status=status.HTTP_200_OK,
        )

        if is_new_cookie:
            response.set_cookie(
                settings.SUGGESTIONS_ANON_COOKIE_NAME,
                anon_id,
                max_age=settings.SUGGESTIONS_ANON_COOKIE_MAX_AGE,
                httponly=True,
                samesite="Lax",
                secure=settings.SUGGESTIONS_ANON_COOKIE_SECURE,
            )

        return response


@extend_schema(
    tags=["Suggestions"],
    summary="Отправить новый запрос",
    request=SuggestionSubmitSerializer,
    responses={
        200: OpenApiResponse(description="Дубль — возвращаем existing_id"),
        201: OpenApiResponse(description="Создан новый запрос"),
        400: OpenApiResponse(description="Некорректный запрос"),
    },
)
class SuggestionSubmitAPIView(APIView):
    def post(self, request):
        serializer = SuggestionSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        captcha_response = enforce_captcha(
            serializer.validated_data.get("captcha_token"),
            remote_ip=get_client_ip(request),
        )
        if captcha_response is not None:
            return captcha_response

        title = serializer.validated_data["title"].strip()
        description = serializer.validated_data["description"].strip()
        category_id = serializer.validated_data.get("category_id")
        custom_category = serializer.validated_data.get("custom_category")
        city_id = serializer.validated_data["city_id"]

        if custom_category:
            description = f"{description}\n\nКатегория: {custom_category}"

        normalized = normalize_title(title)
        duplicate = Suggestion.objects.filter(title_normalized=normalized).first()
        if duplicate:
            return Response(
                {
                    "success": True,
                    "created": False,
                    "existing_id": str(duplicate.id),
                },
                status=status.HTTP_200_OK,
            )

        suggestion = Suggestion.objects.create(
            title=title,
            description=description,
            title_ru=title,
            title_en=title,
            title_ka=title,
            description_ru=description,
            description_en=description,
            description_ka=description,
            submitter_email=(serializer.validated_data.get("submitter_email") or "").strip(),
            city=City.objects.filter(id=city_id, is_active=True).first(),
            status=SuggestionStatus.NEW,
            source=SuggestionSource.USER_SUBMITTED,
            is_public=False,
        )

        if category_id:
            suggestion.category = Category.objects.filter(id=category_id, is_active=True).first()
            suggestion.save(update_fields=["category", "updated_at"])

        return Response(
            {
                "success": True,
                "created": True,
                "id": str(suggestion.id),
            },
            status=status.HTTP_201_CREATED,
        )


@extend_schema(
    tags=["Contacts"],
    summary="Отправить обращение из формы контактов",
    request=ContactSubmitSerializer,
    responses={
        201: OpenApiResponse(description="Обращение принято"),
        400: OpenApiResponse(description="Некорректный запрос"),
    },
)
class ContactSubmitAPIView(APIView):
    def post(self, request):
        serializer = ContactSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        captcha_response = enforce_captcha(
            serializer.validated_data.get("captcha_token"),
            remote_ip=get_client_ip(request),
        )
        if captcha_response is not None:
            return captcha_response

        ip = get_client_ip(request) or None
        user_agent = (request.META.get("HTTP_USER_AGENT") or "").strip()[:512]

        data = serializer.validated_data

        contact_request = ContactRequest.objects.create(
            name=data["name"],
            email=data["email"],
            request_type=data["type"],
            message=data["message"],
            locale=data.get("locale") or "ru",
            # Refund-поля (пустые для остальных типов)
            certificate_public_id=(data.get("certificate_public_id") or "").strip(),
            purchase_email=(data.get("purchase_email") or "").strip(),
            purchase_date=data.get("purchase_date") or None,
            purchase_amount_gel=data.get("purchase_amount_gel"),
            refund_reason_category=(data.get("refund_reason_category") or "").strip(),
            # Partner-поля
            company_name=(data.get("company_name") or "").strip(),
            company_website=(data.get("company_website") or "").strip(),
            company_phone=(data.get("company_phone") or "").strip(),
            company_city=(data.get("company_city") or "").strip(),
            service_category=(data.get("service_category") or "").strip(),
            ip_address=ip,
            user_agent=user_agent,
        )

        notify_emails = getattr(settings, "CONTACT_FORM_NOTIFY_TO", [])
        if not notify_emails:
            logger.warning(
                "Contact form email notifications are disabled (CONTACT_FORM_NOTIFY_TO is empty)",
                extra={
                    "contact_request_id": str(contact_request.id),
                },
            )
        else:
            try:
                from django.core.mail import send_mail

                extra_lines: list[str] = []
                if contact_request.request_type == "refund":
                    extra_lines.extend(
                        [
                            "",
                            "Refund details:",
                            f"  Certificate: {contact_request.certificate_public_id or '-'}",
                            f"  Purchase email: {contact_request.purchase_email or '-'}",
                            f"  Purchase date: {contact_request.purchase_date or '-'}",
                            f"  Amount GEL: {contact_request.purchase_amount_gel or '-'}",
                            f"  Reason: {contact_request.refund_reason_category or '-'}",
                        ]
                    )
                elif contact_request.request_type == "partners":
                    extra_lines.extend(
                        [
                            "",
                            "Partner details:",
                            f"  Company: {contact_request.company_name or '-'}",
                            f"  Website: {contact_request.company_website or '-'}",
                            f"  Phone: {contact_request.company_phone or '-'}",
                            f"  City: {contact_request.company_city or '-'}",
                            f"  Service category: {contact_request.service_category or '-'}",
                        ]
                    )
                extras = "\n".join(extra_lines)

                sent_count = send_mail(
                    subject=f"[Expera] New contact request ({contact_request.request_type})",
                    message=(
                        "New contact form submission received.\n\n"
                        f"Name: {contact_request.name}\n"
                        f"Email: {contact_request.email}\n"
                        f"Type: {contact_request.request_type}\n"
                        f"Locale: {contact_request.locale}\n"
                        f"IP: {contact_request.ip_address or '-'}\n"
                        f"UA: {contact_request.user_agent or '-'}\n"
                        f"{extras}\n\n"
                        f"Message:\n{contact_request.message}\n"
                    ),
                    from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@expera.local"),
                    recipient_list=notify_emails,
                    fail_silently=False,
                )

                logger.info(
                    "Contact form email notification sent",
                    extra={
                        "contact_request_id": str(contact_request.id),
                        "notify_emails": notify_emails,
                        "sent_count": sent_count,
                    },
                )
            except Exception:
                logger.exception(
                    "Contact form email notification failed",
                    extra={
                        "contact_request_id": str(contact_request.id),
                        "notify_emails": notify_emails,
                    },
                )

        request_type_label = ContactRequestType(contact_request.request_type).label

        return Response(
            {
                "success": True,
                "id": str(contact_request.id),
                "request_type": contact_request.request_type,
                "request_type_label": request_type_label,
            },
            status=status.HTTP_201_CREATED,
        )

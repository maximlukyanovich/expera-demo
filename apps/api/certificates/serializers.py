from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from catalog.models import Experience, ExperienceOption, Partner
from catalog.serializers import city_locative_i18n, encode_media_url
from catalog.utils import get_experience_cover
from certificates.models import Certificate, CertificateActivation, NoShowReason


def _resolved_cover(obj: Experience):
    """Резолв обложки один раз на объект: URL и выравнивание — два разных поля."""
    cached = getattr(obj, "_resolved_cover_cache", None)
    if cached is None:
        cached = get_experience_cover(obj)
        obj._resolved_cover_cache = cached
    return cached


def get_experience_cover_image_url(obj: Experience, request=None) -> str | None:
    """URL обложки услуги для экранов сертификата и партнёра.

    Резолв делегирован общему `get_experience_cover`: раньше здесь жила своя
    урезанная копия цепочки, которая не знала про фолбэк на первое фото галереи,
    и сертификат показывал заглушку там, где каталог показывал фотографию.
    """
    url = _resolved_cover(obj).url or None
    if not url:
        return None
    if request:
        url = request.build_absolute_uri(url)
    return encode_media_url(url)


def get_experience_cover_position_y(obj: Experience) -> int:
    """Выравнивание кадрирования той картинки, что вернул резолвер."""
    return _resolved_cover(obj).position_y


class ExperienceRefSerializer(serializers.ModelSerializer):
    city = serializers.CharField(source="city.slug")
    # Тот же локатив, что и в каталоге: страница сертификата называет услугу
    # так же, как витрина, — «Свадебная фотосессия в Батуми».
    city_locative_i18n = serializers.SerializerMethodField()
    title_i18n = serializers.SerializerMethodField()
    cover_image_url = serializers.SerializerMethodField()
    cover_image_position_y = serializers.SerializerMethodField()

    class Meta:
        model = Experience
        fields = (
            "slug",
            "title",
            "title_i18n",
            "city",
            "city_locative_i18n",
            "price_gel",
            "cover_image_url",
            "cover_image_position_y",
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_city_locative_i18n(self, obj: Experience):
        return city_locative_i18n(obj.city)

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_title_i18n(self, obj):
        return {
            "ru": obj.title_ru,
            "en": obj.title_en,
            "ka": obj.title_ka,
        }

    def get_cover_image_url(self, obj: Experience):
        return get_experience_cover_image_url(obj, self.context.get("request"))

    @extend_schema_field(OpenApiTypes.INT)
    def get_cover_image_position_y(self, obj: Experience):
        return get_experience_cover_position_y(obj)


class PartnerContactItemSerializer(serializers.ModelSerializer):
    """Один кастомный контакт партнёра — отдаётся в `partner.contacts[]`."""

    class Meta:
        from catalog.models import PartnerContact as _PartnerContact
        model = _PartnerContact
        fields = ("id", "type", "label", "value", "link")


class PartnerInfoSerializer(serializers.ModelSerializer):
    """Публичные данные партнёра, видимые клиенту на странице активации.

    `email` / `phone` оставлены в payload для обратной совместимости (старые
    клиенты ещё могут на них смотреть), но новый UI берёт только `contacts`
    и `contact_info_i18n`. Когда фронт обновится по всей цепочке окружений,
    `email` / `phone` можно будет убрать из выдачи.
    """
    contact_info_i18n = serializers.SerializerMethodField()
    contacts = PartnerContactItemSerializer(many=True, read_only=True)

    class Meta:
        model = Partner
        fields = (
            "name",
            "email",
            "phone",
            "contact_info",
            "contact_info_i18n",
            "contacts",
        )

    def get_contact_info_i18n(self, obj):
        return {
            "ru": getattr(obj, "contact_info_ru", "") or obj.contact_info or "",
            "en": getattr(obj, "contact_info_en", "") or obj.contact_info or "",
            "ka": getattr(obj, "contact_info_ka", "") or obj.contact_info or "",
        }


class ActivatedExperienceSerializer(serializers.ModelSerializer):
    partner = PartnerInfoSerializer()
    title_i18n = serializers.SerializerMethodField()
    cover_image_url = serializers.SerializerMethodField()
    cover_image_position_y = serializers.SerializerMethodField()
    meeting_point_i18n = serializers.SerializerMethodField()
    activity_area_i18n = serializers.SerializerMethodField()
    meeting_point_address_i18n = serializers.SerializerMethodField()
    meeting_point_lat = serializers.SerializerMethodField()
    meeting_point_lng = serializers.SerializerMethodField()
    exact_address_i18n = serializers.SerializerMethodField()
    city = serializers.CharField(source="city.slug")

    class Meta:
        model = Experience
        fields = (
            "slug",
            "title",
            "title_i18n",
            "city",
            "price_gel",
            "cover_image_url",
            "cover_image_position_y",
            "meeting_point",
            "meeting_point_i18n",
            "activity_area",
            "activity_area_i18n",
            "meeting_point_address",
            "meeting_point_address_i18n",
            "meeting_point_lat",
            "meeting_point_lng",
            "meeting_place_is_venue",
            "exact_address_i18n",
            "partner",
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_title_i18n(self, obj):
        return {
            "ru": obj.title_ru or obj.title,
            "en": obj.title_en or obj.title,
            "ka": obj.title_ka or obj.title,
        }

    def get_cover_image_url(self, obj: Experience):
        return get_experience_cover_image_url(obj, self.context.get("request"))

    @extend_schema_field(OpenApiTypes.INT)
    def get_cover_image_position_y(self, obj: Experience):
        return get_experience_cover_position_y(obj)

    def get_meeting_point_i18n(self, obj):
        return {
            "ru": getattr(obj, "meeting_point_ru", "") or obj.meeting_point or "",
            "en": getattr(obj, "meeting_point_en", "") or obj.meeting_point or "",
            "ka": getattr(obj, "meeting_point_ka", "") or obj.meeting_point or "",
        }

    def get_activity_area_i18n(self, obj):
        return {
            "ru": getattr(obj, "activity_area_ru", "") or obj.activity_area or "",
            "en": getattr(obj, "activity_area_en", "") or obj.activity_area or "",
            "ka": getattr(obj, "activity_area_ka", "") or obj.activity_area or "",
        }

    def get_meeting_point_address_i18n(self, obj):
        return {
            "ru": getattr(obj, "meeting_point_address_ru", "") or obj.meeting_point_address or "",
            "en": getattr(obj, "meeting_point_address_en", "") or obj.meeting_point_address or "",
            "ka": getattr(obj, "meeting_point_address_ka", "") or obj.meeting_point_address or "",
        }

    def get_meeting_point_lat(self, obj):
        if obj.meeting_point_lat is None:
            return None
        return float(obj.meeting_point_lat)

    def get_meeting_point_lng(self, obj):
        if obj.meeting_point_lng is None:
            return None
        return float(obj.meeting_point_lng)

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_exact_address_i18n(self, obj):
        return {
            "ru": getattr(obj, "exact_address_ru", "") or "",
            "en": getattr(obj, "exact_address_en", "") or "",
            "ka": getattr(obj, "exact_address_ka", "") or "",
        }


class ExperienceOptionRefSerializer(serializers.ModelSerializer):
    price_gel = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        coerce_to_string=True,
    )

    # Плоское название значения раздела: в ответе сертификата словаря разделов
    # нет, а показать «гончарный круг» надо.
    group_value_title_i18n = serializers.SerializerMethodField()

    class Meta:
        model = ExperienceOption
        fields = (
            "id",
            "person_count",
            "duration_minutes",
            "group_value_title_i18n",
            "price_gel",
            "is_available",
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_group_value_title_i18n(self, obj: ExperienceOption):
        group_value = obj.group_value
        if group_value is None:
            return None
        fallback = group_value.title or ""
        return {
            "ru": group_value.title_ru or fallback,
            "en": group_value.title_en or fallback,
            "ka": group_value.title_ka or fallback,
        }


class CertificateActivationListItemSerializer(serializers.ModelSerializer):
    experience = ActivatedExperienceSerializer()
    # Опция нужна, чтобы показать «N чел.» в списке активаций на странице
    # сертификата — берём person_count из снапшота experience_option.
    experience_option = ExperienceOptionRefSerializer(allow_null=True)
    # Что именно было активировано, зафиксированное в момент активации. Пара к
    # locked_price_gel: читать надо его, а не живую опцию — партнёр мог
    # переименовать формат уже после продажи.
    variant_snapshot = serializers.JSONField(read_only=True)
    # Зафиксированная при активации сумма за выбранную опцию. На фронте именно
    # её нужно показывать в карточке активации, а не денормализованную
    # минимальную цену услуги (experience.price_gel за 1 человека).
    locked_price_gel = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        coerce_to_string=True,
    )
    has_review = serializers.SerializerMethodField()
    is_review_available = serializers.SerializerMethodField()

    class Meta:
        model = CertificateActivation
        fields = (
            "id",
            "status",
            "redemption_code",
            "experience",
            "experience_option",
            "variant_snapshot",
            "locked_price_gel",
            "activated_at",
            "booking_date",
            "booking_confirmed_at",
            "booking_declined_at",
            "redeemed_at",
            "no_show_at",
            "has_review",
            "is_review_available",
        )

    def get_has_review(self, obj: CertificateActivation) -> bool:
        return hasattr(obj, "review")

    def get_is_review_available(self, obj: CertificateActivation) -> bool:
        return obj.status == "redeemed" and not hasattr(obj, "review")


class CertificateSerializer(serializers.ModelSerializer):
    initial_amount_gel = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        coerce_to_string=True,
    )
    balance_gel = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        coerce_to_string=True,
    )
    # Цена, зафиксированная при выборе услуги. Именно её списывает активация
    # (см. `certificates.views`), поэтому клиент обязан показывать её, а не
    # live-цену каталога: иначе при росте цены партнёром сводка перед активацией
    # покажет одно, а спишется другое. Null — legacy-сертификаты без снапшота.
    selected_experience_price_gel = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        coerce_to_string=True,
        allow_null=True,
        read_only=True,
    )

    status = serializers.SerializerMethodField()
    is_expired = serializers.SerializerMethodField()
    voucher_mode = serializers.SerializerMethodField()
    short_code = serializers.CharField(read_only=True)

    gifted_experience = ExperienceRefSerializer(allow_null=True)
    selected_experience = ExperienceRefSerializer(allow_null=True)
    selected_experience_option = ExperienceOptionRefSerializer(allow_null=True)
    activations = CertificateActivationListItemSerializer(many=True, read_only=True)

    class Meta:
        model = Certificate
        fields = (
            "public_id",
            "short_code",
            "status",
            "is_expired",
            "voucher_mode",
            "initial_amount_gel",
            "balance_gel",
            "valid_from",
            "expires_at",
            "gifted_experience",
            "gifted_experience_person_count",
            "gifted_experience_variant_snapshot",
            "selected_experience",
            "selected_experience_option",
            "selected_experience_person_count",
            "selected_experience_price_gel",
            "selected_experience_variant_snapshot",
            "activations",
            "gifted_experience_was_replaced",
            "recipient_name",
            "sender_message",
            "created_at",
        )

    def get_is_expired(self, obj: Certificate) -> bool:
        return obj.is_expired

    def get_voucher_mode(self, obj: Certificate) -> bool:
        # Глобальный флаг процесса (одинаков для всех сертификатов) — фронт гейтит UI по нему,
        # чтобы не рассинхронизировать режим backend/web. См. docs/business/VOUCHER_MODE_SPEC.md
        return getattr(settings, "CERTIFICATE_VOUCHER_MODE", False)

    def get_status(self, obj: Certificate) -> str:
        if getattr(obj, "refunded_at", None):
            return "refunded"
        if obj.is_expired:
            return "expired"
        valid_from = getattr(obj, "valid_from", None)
        if valid_from and timezone.now() < valid_from:
            return "not_yet_valid"
        if obj.balance_gel <= 0:
            return "depleted"
        return "active"


class CertificateSelectExperienceRequestSerializer(serializers.Serializer):
    experience_slug = serializers.SlugField()
    experience_option_id = serializers.UUIDField(required=False, allow_null=True)


class CertificateActivationSerializer(serializers.ModelSerializer):
    locked_price_gel = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        coerce_to_string=True,
    )
    experience = ActivatedExperienceSerializer()
    experience_option = ExperienceOptionRefSerializer(allow_null=True)
    variant_snapshot = serializers.JSONField(read_only=True)
    allowed_actions = serializers.SerializerMethodField()
    is_overdue = serializers.BooleanField(read_only=True)
    overdue_days = serializers.IntegerField(read_only=True)

    class Meta:
        model = CertificateActivation
        fields = (
            "id",
            "status",
            "experience",
            "experience_option",
            "variant_snapshot",
            "locked_price_gel",
            "activated_at",
            "booking_date",
            "booking_confirmed_at",
            "booking_declined_at",
            "booking_declined_reason",
            "redeemed_at",
            "no_show_at",
            "no_show_comment",
            "redemption_code",
            "allowed_actions",
            "is_overdue",
            "overdue_days",
        )

    def get_allowed_actions(self, obj: CertificateActivation) -> list[str]:
        return obj.get_allowed_actions()


class ActivationServiceSerializer(serializers.ModelSerializer):
    city = serializers.CharField(source="city.slug")
    title_i18n = serializers.SerializerMethodField()
    short_description_i18n = serializers.SerializerMethodField()
    cover_image_url = serializers.SerializerMethodField()
    cover_image_position_y = serializers.SerializerMethodField()

    class Meta:
        model = Experience
        fields = (
            "id",
            "slug",
            "title",
            "title_i18n",
            "short_description",
            "short_description_i18n",
            "city",
            "cover_image_url",
            "cover_image_position_y",
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_title_i18n(self, obj):
        return {
            "ru": obj.title_ru,
            "en": obj.title_en,
            "ka": obj.title_ka,
        }

    def get_cover_image_url(self, obj: Experience):
        return get_experience_cover_image_url(obj, self.context.get("request"))

    @extend_schema_field(OpenApiTypes.INT)
    def get_cover_image_position_y(self, obj: Experience):
        return get_experience_cover_position_y(obj)

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_short_description_i18n(self, obj):
        return {
            "ru": getattr(obj, "short_description_ru", obj.short_description),
            "en": getattr(obj, "short_description_en", obj.short_description),
            "ka": getattr(obj, "short_description_ka", obj.short_description),
        }


class PartnerActivationSoftSerializer(serializers.Serializer):
    overdue_days = serializers.IntegerField()
    is_overdue = serializers.BooleanField()


class PartnerActivationSummarySerializer(serializers.ModelSerializer):
    service = ActivationServiceSerializer(source="experience")
    # Снапшот, а не FK на опцию: партнёр должен видеть проданное, а не текущее
    # состояние каталога. Переименовал формат после продажи — оказать обязан
    # прежний, иначе получатель придёт не на то, что купил.
    variant_snapshot = serializers.JSONField(read_only=True)
    city = serializers.CharField(source="experience.city.slug")
    price_total = serializers.DecimalField(
        source="locked_price_gel",
        max_digits=10,
        decimal_places=2,
        coerce_to_string=True,
    )
    allowed_actions = serializers.SerializerMethodField()
    soft = serializers.SerializerMethodField()

    class Meta:
        model = CertificateActivation
        fields = (
            "id",
            "status",
            "service",
            "variant_snapshot",
            "activated_at",
            "booking_date",
            "booking_confirmed_at",
            "booking_declined_at",
            "redeemed_at",
            "no_show_at",
            "city",
            "price_total",
            "allowed_actions",
            "soft",
        )

    def get_allowed_actions(self, obj: CertificateActivation) -> list[str]:
        return obj.get_allowed_actions()

    @extend_schema_field(PartnerActivationSoftSerializer)
    def get_soft(self, obj: CertificateActivation):
        return {
            "overdue_days": obj.overdue_days,
            "is_overdue": obj.is_overdue,
        }


class PartnerLookupRequestSerializer(serializers.Serializer):
    redemption_code = serializers.CharField(max_length=6)


class PartnerLookupResponseSerializer(PartnerActivationSummarySerializer):
    activation_id = serializers.UUIDField(source="id")
    tokenized_url = serializers.SerializerMethodField()

    class Meta(PartnerActivationSummarySerializer.Meta):
        fields = (
            "activation_id",
            "status",
            "service",
            "variant_snapshot",
            "activated_at",
            "booking_date",
            "booking_confirmed_at",
            "booking_declined_at",
            "redeemed_at",
            "no_show_at",
            "city",
            "price_total",
            "allowed_actions",
            "tokenized_url",
            "soft",
        )

    @extend_schema_field(OpenApiTypes.URI)
    def get_tokenized_url(self, obj):
        return self.context.get("tokenized_url", "")


class PartnerDeclineBookingRequestSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True)


class PartnerConfirmBookingRequestSerializer(serializers.Serializer):
    booking_date = serializers.DateTimeField(required=False, allow_null=True)


class PartnerRescheduleBookingRequestSerializer(serializers.Serializer):
    booking_date = serializers.DateTimeField(required=True)


class PartnerNoShowRequestSerializer(serializers.Serializer):
    reason_id = serializers.IntegerField()
    comment = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        reason_id = attrs["reason_id"]
        reason = NoShowReason.objects.filter(id=reason_id, is_active=True).first()
        if reason is None:
            raise serializers.ValidationError({"reason_id": "Причина не найдена."})

        comment = (attrs.get("comment") or "").strip()
        requires_comment = reason.requires_comment or reason.code == "other"
        if requires_comment and not comment:
            raise serializers.ValidationError({
                "comment": "Комментарий обязателен для выбранной причины.",
            })

        attrs["reason"] = reason
        attrs["comment"] = comment
        return attrs


class NoShowReasonSerializer(serializers.ModelSerializer):
    class Meta:
        model = NoShowReason
        fields = (
            "id",
            "code",
            "title_i18n",
            "requires_comment",
            "sort_order",
        )


class CertificatePurchaseRequestSerializer(serializers.Serializer):
    """Запрос на покупку сертификата (stub: создаёт сертификат без реальной оплаты)."""

    experience_slug = serializers.SlugField()
    experience_option_id = serializers.UUIDField(required=False, allow_null=True)
    buyer_email = serializers.EmailField()
    recipient_email = serializers.EmailField(required=False, allow_blank=True)
    recipient_same_as_buyer = serializers.BooleanField(default=False)
    recipient_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    sender_message = serializers.CharField(required=False, allow_blank=True, max_length=250)
    locale = serializers.ChoiceField(choices=("ru", "en", "ka"), required=False)
    valid_from = serializers.DateTimeField(required=False, allow_null=True)
    # Антиспам — токен Cloudflare Turnstile, проверяется на бэке.
    captcha_token = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        slug = attrs["experience_slug"]
        experience = (
            Experience.objects.filter(slug=slug, is_active=True)
            .select_related("city")
            .first()
        )
        if experience is None:
            raise serializers.ValidationError(
                {"experience_slug": "Услуга не найдена или недоступна."}
            )

        # Voucher-mode: получатель средств (партнёр) фиксируется в момент покупки —
        # услугу без привязанного партнёра продавать нельзя.
        if getattr(settings, "CERTIFICATE_VOUCHER_MODE", False) and experience.partner_id is None:
            raise serializers.ValidationError(
                {"experience_slug": "Услуга не привязана к партнёру и недоступна для покупки."}
            )

        attrs["experience"] = experience

        option_id = attrs.get("experience_option_id")
        if option_id:
            option = ExperienceOption.objects.filter(
                id=option_id, experience=experience, is_available=True
            ).first()
            if option is None:
                raise serializers.ValidationError(
                    {"experience_option_id": "Вариант услуги не найден или недоступен."}
                )
            attrs["option"] = option
        else:
            attrs["option"] = None

        # Если получатель = покупатель, зеркалим email
        if attrs.get("recipient_same_as_buyer"):
            attrs["recipient_email"] = attrs["buyer_email"]

        now = timezone.now()
        valid_from = attrs.get("valid_from") or now

        # Прошлое допускаем: в этом случае отправка произойдёт сразу,
        # а сертификат будет считаться действующим.
        if valid_from > now + timedelta(days=365):
            raise serializers.ValidationError({
                "valid_from": "Дата начала действия слишком далеко в будущем.",
            })

        attrs["valid_from"] = valid_from

        attrs["locale"] = attrs.get("locale") or "ru"

        return attrs


class CertificatePurchaseResponseSerializer(serializers.Serializer):
    """Ответ на успешную покупку сертификата."""

    public_id = serializers.UUIDField()
    amount_gel = serializers.DecimalField(max_digits=10, decimal_places=2, coerce_to_string=True)
    buyer_email = serializers.EmailField()
    recipient_email = serializers.EmailField()
    valid_from = serializers.DateTimeField()
    expires_at = serializers.DateTimeField()


from django.conf import settings
from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

from catalog.models import Category, City
from catalog.serializers import CategoryRefSerializer, ExperienceListItemSerializer
from suggestions.models import RefundReasonCategory, Suggestion
from suggestions.utils import resolve_interest_level


class CityRefSerializer(serializers.ModelSerializer):
    class Meta:
        model = City
        fields = (
            "id",
            "slug",
            "title",
        )


class SuggestionListSerializer(serializers.ModelSerializer):
    short_description = serializers.SerializerMethodField()
    title_i18n = serializers.SerializerMethodField()
    short_description_i18n = serializers.SerializerMethodField()
    city = CityRefSerializer(read_only=True)
    category = CategoryRefSerializer(read_only=True)
    interest_level = serializers.SerializerMethodField()
    experience_slug = serializers.SerializerMethodField()
    experience_title = serializers.SerializerMethodField()
    experience_card = serializers.SerializerMethodField()

    class Meta:
        model = Suggestion
        fields = (
            "id",
            "title",
            "title_i18n",
            "short_description",
            "short_description_i18n",
            "city",
            "category",
            "experience_slug",
            "experience_title",
            "experience_card",
            "status",
            "interest_level",
        )

    def get_short_description(self, obj):
        max_len = getattr(settings, "SUGGESTIONS_SHORT_DESCRIPTION_LENGTH", 160)
        text = (obj.description or "").strip()
        if len(text) <= max_len:
            return text
        return f"{text[:max_len].rstrip()}..."

    def get_title_i18n(self, obj):
        return {
            "ru": obj.title_ru,
            "en": obj.title_en,
            "ka": obj.title_ka,
        }

    def get_short_description_i18n(self, obj):
        return {
            "ru": obj.description_ru or "",
            "en": obj.description_en or "",
            "ka": obj.description_ka or "",
        }

    def get_interest_level(self, obj):
        thresholds = getattr(settings, "SUGGESTIONS_INTEREST_THRESHOLDS", {})
        votes_count = getattr(obj, "recent_votes_count", None)
        if votes_count is None:
            votes_count = 0
        return resolve_interest_level(votes_count, thresholds)

    def get_experience_slug(self, obj):
        experience = getattr(obj, "experience", None)
        if not experience:
            return None
        return experience.slug

    def get_experience_title(self, obj):
        experience = getattr(obj, "experience", None)
        if not experience:
            return None
        return experience.title

    @extend_schema_field(ExperienceListItemSerializer)
    def get_experience_card(self, obj):
        experience = getattr(obj, "experience", None)
        if not experience:
            return None
        
        # Используем полный сериализатор каталога вместо ручного построения
        return ExperienceListItemSerializer(experience).data


class SuggestionSubmitSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(allow_blank=True)
    submitter_email = serializers.EmailField(required=False, allow_blank=True)
    city_id = serializers.UUIDField()
    category_id = serializers.UUIDField(required=False, allow_null=True)
    custom_category = serializers.CharField(required=False, allow_blank=True)
    captcha_token = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        title_min = getattr(settings, "SUGGESTIONS_TITLE_MIN_LENGTH", 3)
        desc_min = getattr(settings, "SUGGESTIONS_DESCRIPTION_MIN_LENGTH", 10)

        title = (attrs.get("title") or "").strip()
        description = (attrs.get("description") or "").strip()

        if len(title) < title_min:
            raise serializers.ValidationError(
                {
                    "title": f"Минимальная длина заголовка — {title_min} символов.",
                }
            )

        if len(description) < desc_min:
            raise serializers.ValidationError(
                {
                    "description": f"Минимальная длина описания — {desc_min} символов.",
                }
            )

        category_id = attrs.get("category_id")
        custom_category = (attrs.get("custom_category") or "").strip()

        if category_id and custom_category:
            raise serializers.ValidationError(
                {
                    "non_field_errors": "Можно передать либо category_id, либо custom_category.",
                }
            )

        attrs["custom_category"] = custom_category

        return attrs

    def validate_city_id(self, value):
        if not City.objects.filter(id=value, is_active=True).exists():
            raise serializers.ValidationError("Выберите корректный город.")
        return value

    def validate_category_id(self, value):
        if value and not Category.objects.filter(id=value, is_active=True).exists():
            raise serializers.ValidationError("Выберите корректную категорию.")
        return value


# Единый источник — enum модели, чтобы список причин не рассинхронивался
# с `RefundReasonCategory` и с messages фронта.
REFUND_REASON_CHOICES = RefundReasonCategory.values


class ContactSubmitSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    email = serializers.EmailField(max_length=254)
    type = serializers.ChoiceField(choices=["hello", "support", "refund", "partners"])
    message = serializers.CharField()
    locale = serializers.CharField(required=False, allow_blank=True, max_length=8)

    # Refund-поля
    certificate_public_id = serializers.CharField(
        required=False, allow_blank=True, max_length=64
    )
    purchase_email = serializers.EmailField(required=False, allow_blank=True, max_length=254)
    purchase_date = serializers.DateField(required=False, allow_null=True)
    purchase_amount_gel = serializers.DecimalField(
        required=False,
        allow_null=True,
        max_digits=10,
        decimal_places=2,
    )
    refund_reason_category = serializers.ChoiceField(
        choices=REFUND_REASON_CHOICES, required=False, allow_blank=True
    )

    # Partner-поля
    company_name = serializers.CharField(required=False, allow_blank=True, max_length=255)
    company_website = serializers.CharField(required=False, allow_blank=True, max_length=255)
    company_phone = serializers.CharField(required=False, allow_blank=True, max_length=32)
    company_city = serializers.CharField(required=False, allow_blank=True, max_length=64)
    service_category = serializers.CharField(required=False, allow_blank=True, max_length=64)

    # Антиспам — токен Cloudflare Turnstile, проверяется на бэке.
    captcha_token = serializers.CharField(required=False, allow_blank=True)

    def validate_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Минимальная длина имени — 2 символа.")
        return value

    def validate_message(self, value):
        value = value.strip()
        if len(value) < 5:
            raise serializers.ValidationError("Минимальная длина сообщения — 5 символов.")
        return value

    def validate_locale(self, value):
        value = (value or "").strip().lower()
        if value and value not in {"ru", "en", "ka"}:
            raise serializers.ValidationError("Некорректная локаль.")
        return value or "ru"

    def validate(self, attrs):
        request_type = attrs.get("type")
        errors: dict[str, list[str]] = {}

        if request_type == "refund":
            if not (attrs.get("certificate_public_id") or "").strip():
                errors["certificate_public_id"] = ["Укажите ID сертификата."]
            if not (attrs.get("purchase_email") or "").strip():
                errors["purchase_email"] = ["Укажите email, на который была оформлена покупка."]
            # Причина обращения — необязательна: при законном отказе в течение 14 дней
            # потребитель не обязан её указывать, и требовать её как условие подачи
            # запроса нельзя. Обязательными остаются только данные идентификации
            # платежа (номер сертификата и email покупки).

        if request_type == "partners":
            if not (attrs.get("company_name") or "").strip():
                errors["company_name"] = ["Укажите название компании."]

        if errors:
            raise serializers.ValidationError(errors)

        return attrs

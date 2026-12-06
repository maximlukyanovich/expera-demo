from decimal import Decimal
from urllib.parse import quote, unquote, urlsplit, urlunsplit

from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field
from drf_spectacular.types import OpenApiTypes

from .models import (
    Category,
    City,
    Experience,
    ExperienceMedia,
    ExperienceOption,
    ExperienceOptionGroup,
    ExperienceOptionGroupValue,
    Partner,
    Review,
    Subcategory,
    Tag,
)
from .pricing import compute_promo_factor
from .seasonality import active_seasons_from_months, is_year_round_from_months
from .utils import get_experience_cover


def encode_media_url(url: str) -> str:
    parts = urlsplit(url)
    normalized_path = unquote(parts.path)
    safe_path = quote(normalized_path, safe="/")
    return urlunsplit((parts.scheme, parts.netloc, safe_path, parts.query, parts.fragment))


class SubcategoryRefSerializer(serializers.ModelSerializer):
    title_i18n = serializers.SerializerMethodField()

    class Meta:
        model = Subcategory
        fields = (
            "slug",
            "title",
            "title_i18n",
            "icon",
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_title_i18n(self, obj):
        return {
            "ru": obj.title_ru,
            "en": obj.title_en,
            "ka": obj.title_ka,
        }


def city_locative_i18n(city) -> dict[str, str]:
    """Формы «где» по языкам — «в Батуми», «in Batumi», «ბათუმში».

    Читаем языковые поля напрямую, минуя дескриптор modeltranslation: тот при
    незаполненном переводе отдаёт русскую фразу, а показать «в Батуми» внутри
    грузинского заголовка хуже, чем не показать город вовсе. Пустая строка —
    сигнал фронту оставить заголовок без города.
    """
    if city is None:
        return {"ru": "", "en": "", "ka": ""}
    return {
        "ru": city.title_locative_ru or "",
        "en": city.title_locative_en or "",
        "ka": city.title_locative_ka or "",
    }


class CitySerializer(serializers.ModelSerializer):
    # Тот же локатив, что и в карточке услуги: SEO страниц каталога и категории
    # знает только слаг города из фильтра, карточки там может не быть вовсе.
    title_locative_i18n = serializers.SerializerMethodField(
        help_text=(
            "Город в форме «где» с предлогом, по языкам: «в Батуми», "
            "«in Batumi», «ბათუმში». Пустая строка — форма не задана."
        ),
    )

    class Meta:
        model = City
        fields = (
            "id",
            "slug",
            "title",
            "title_locative_i18n",
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_title_locative_i18n(self, obj: City):
        return city_locative_i18n(obj)


class CategorySerializer(serializers.ModelSerializer):
    # modeltranslation автоматически добавляет поля title_ru, title_en, title_ka
    # но для API отдаём как i18n структуру
    title_i18n = serializers.SerializerMethodField()
    description_i18n = serializers.SerializerMethodField()
    subcategories = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = (
            "id",
            "slug",
            "title",
            "title_i18n",
            "description",
            "description_i18n",
            "image_url",
            "icon",
            "subcategories",
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_title_i18n(self, obj):
        return {
            "ru": obj.title_ru,
            "en": obj.title_en,
            "ka": obj.title_ka,
        }

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_description_i18n(self, obj):
        return {
            "ru": obj.description_ru or "",
            "en": obj.description_en or "",
            "ka": obj.description_ka or "",
        }

    @extend_schema_field(SubcategoryRefSerializer(many=True))
    def get_subcategories(self, obj):
        subcategories = obj.subcategories.filter(is_active=True).order_by("title")
        return SubcategoryRefSerializer(subcategories, many=True).data


class CategoryRefSerializer(serializers.ModelSerializer):
    title_i18n = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = (
            "slug",
            "title",
            "title_i18n",
            "image_url",
            "icon",
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_title_i18n(self, obj):
        return {
            "ru": obj.title_ru,
            "en": obj.title_en,
            "ka": obj.title_ka,
        }


class SubcategorySerializer(serializers.ModelSerializer):
    title_i18n = serializers.SerializerMethodField()
    description_i18n = serializers.SerializerMethodField()

    class Meta:
        model = Subcategory
        fields = (
            "id",
            "slug",
            "title",
            "title_i18n",
            "description",
            "description_i18n",
            "icon",
            "category",
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_title_i18n(self, obj):
        return {
            "ru": obj.title_ru,
            "en": obj.title_en,
            "ka": obj.title_ka,
        }

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_description_i18n(self, obj):
        return {
            "ru": obj.description_ru or "",
            "en": obj.description_en or "",
            "ka": obj.description_ka or "",
        }


class TagRefSerializer(serializers.ModelSerializer):
    title_i18n = serializers.SerializerMethodField()

    class Meta:
        model = Tag
        fields = (
            "slug",
            "title_ru",
            "title_en",
            "title_ka",
            "title_i18n",
            "icon",
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_title_i18n(self, obj):
        return {
            "ru": obj.title_ru,
            "en": obj.title_en,
            "ka": obj.title_ka or "",
        }


class TagSerializer(TagRefSerializer):
    class Meta(TagRefSerializer.Meta):
        fields = TagRefSerializer.Meta.fields + (
            "is_active",
            "sort_order",
        )


class ExperienceOptionGroupValueSerializer(serializers.ModelSerializer):
    title_i18n = serializers.SerializerMethodField()

    class Meta:
        model = ExperienceOptionGroupValue
        fields = (
            "id",
            "slug",
            "title",
            "title_i18n",
            "sort_order",
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_title_i18n(self, obj):
        return {
            "ru": obj.title_ru or "",
            "en": obj.title_en or "",
            "ka": obj.title_ka or "",
        }


class ExperienceOptionGroupSerializer(serializers.ModelSerializer):
    """Справочник разделов выбора.

    Отдаётся на уровне услуги, а не вложением в каждую опцию: при двух десятках
    комбинаций один и тот же раздел иначе повторялся бы в каждой строке.
    """
    title_i18n = serializers.SerializerMethodField()
    unit_i18n = serializers.SerializerMethodField()
    values = ExperienceOptionGroupValueSerializer(many=True, read_only=True)

    class Meta:
        model = ExperienceOptionGroup
        fields = (
            "id",
            "kind",
            "slug",
            "title",
            "title_i18n",
            "unit",
            "unit_i18n",
            "sort_order",
            "values",
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_title_i18n(self, obj):
        return {
            "ru": obj.title_ru or "",
            "en": obj.title_en or "",
            "ka": obj.title_ka or "",
        }

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_unit_i18n(self, obj):
        return {
            "ru": obj.unit_ru or "",
            "en": obj.unit_en or "",
            "ka": obj.unit_ka or "",
        }


class ExperienceOptionSerializer(serializers.ModelSerializer):
    price_gel = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        coerce_to_string=True,
    )
    promo_price_gel = serializers.SerializerMethodField()
    # Ссылка на значение раздела, а не вложенный объект: сам раздел лежит
    # в option_groups на уровне услуги.
    group_value_id = serializers.UUIDField(read_only=True, allow_null=True)

    class Meta:
        model = ExperienceOption
        fields = (
            "id",
            "person_count",
            "person_count_is_upper_bound",
            "duration_minutes",
            "group_value_id",
            "price_gel",
            "promo_price_gel",
            "is_available",
        )

    def get_promo_price_gel(self, obj: ExperienceOption):
        """Скидочная цена комбинации или None, если акции нет."""
        factor = compute_promo_factor(obj.experience)
        if factor is None:
            return None
        return str((obj.price_gel * factor).quantize(Decimal("0.01")))


class ExperienceMediaSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()
    alt_text_i18n = serializers.DictField(
        child=serializers.CharField(),
        required=False,
    )

    class Meta:
        model = ExperienceMedia
        fields = (
            "id",
            "media_type",
            "file_url",
            "order",
            "alt_text_i18n",
            "image_position_y",
        )

    def get_file_url(self, obj):
        if obj.file:
            request = self.context.get('request')
            if request:
                return encode_media_url(request.build_absolute_uri(obj.file.url))
            return encode_media_url(obj.file.url)
        return None


class ReviewSerializer(serializers.ModelSerializer):
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = (
            "id",
            "author_name",
            "rating",
            "comment",
            "photo_url",
            "created_at",
        )

    def get_photo_url(self, obj):
        if obj.photo:
            request = self.context.get('request')
            if request:
                return encode_media_url(request.build_absolute_uri(obj.photo.url))
            return encode_media_url(obj.photo.url)
        return None


class ReviewSubmitSerializer(serializers.Serializer):
    certificate_public_id = serializers.UUIDField()
    activation_id = serializers.UUIDField()
    author_name = serializers.CharField(max_length=100)
    reviewer_email = serializers.EmailField(required=False, allow_blank=True)
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        from certificates.models import Certificate, CertificateActivation, CertificateActivationStatus

        certificate_public_id = attrs["certificate_public_id"]
        certificate = Certificate.objects.filter(public_id=certificate_public_id).first()
        if not certificate:
            raise serializers.ValidationError(
                {
                    "certificate_public_id": "Сертификат не найден.",
                }
            )

        activation_id = attrs["activation_id"]
        activation = (
            CertificateActivation.objects
            .select_related("experience")
            .filter(
                id=activation_id,
                certificate=certificate,
                status=CertificateActivationStatus.REDEEMED,
                review__isnull=True,
            )
            .first()
        )

        if not activation:
            raise serializers.ValidationError(
                {
                    "activation_id": "Выбранная активация недоступна для отзыва.",
                }
            )

        attrs["activation"] = activation
        attrs["experience"] = activation.experience
        attrs["comment"] = (attrs.get("comment") or "").strip()
        attrs["author_name"] = attrs["author_name"].strip()
        return attrs


class ExperienceListItemSerializer(serializers.ModelSerializer):
    price_gel = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        coerce_to_string=True,
    )
    promo_price_gel = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        coerce_to_string=True,
        allow_null=True,
    )

    city = serializers.CharField(source="city.slug")
    # Форма едет рядом со слагом прямо в карточке: справочник городов означал бы
    # второй запрос на каждый SSR каталога ради двух коротких строк.
    city_locative_i18n = serializers.SerializerMethodField(
        help_text=(
            "Город в форме «где» с предлогом, по языкам: «в Батуми», "
            "«in Batumi», «ბათუმში». Пустая строка — форма не задана, "
            "город к заголовку не добавляется."
        ),
    )

    title_i18n = serializers.SerializerMethodField()
    short_description_i18n = serializers.SerializerMethodField()
    meeting_point_i18n = serializers.SerializerMethodField()
    activity_area_i18n = serializers.SerializerMethodField()
    meeting_point_address_i18n = serializers.SerializerMethodField()

    categories = serializers.SerializerMethodField()
    primary_category = CategoryRefSerializer(read_only=True)
    subcategories = SubcategoryRefSerializer(many=True, read_only=True)
    tags = TagRefSerializer(many=True, read_only=True)
    options = ExperienceOptionSerializer(many=True, read_only=True)
    option_groups = ExperienceOptionGroupSerializer(many=True, read_only=True)
    active_seasons = serializers.SerializerMethodField()
    is_year_round = serializers.SerializerMethodField()

    # Средний рейтинг из одобренных отзывов
    average_rating = serializers.SerializerMethodField()
    reviews_count = serializers.SerializerMethodField()

    cover_image_url = serializers.SerializerMethodField()
    # Одноимённое модельное поле перекрыто намеренно: клиенту нужна не настройка
    # услуги, а выравнивание той картинки, которая реально уехала в
    # `cover_image_url`. При фолбэке на галерею это выравнивание фото.
    cover_image_position_y = serializers.SerializerMethodField(
        help_text=(
            "Вертикальное выравнивание кадрирования обложки, 0…100 "
            "(как CSS object-position). Соответствует картинке из cover_image_url: "
            "при фолбэке на галерею это выравнивание первого фото."
        ),
    )

    class Meta:
        model = Experience
        fields = (
            "id",
            "slug",
            "title",
            "title_i18n",
            "short_description",
            "short_description_i18n",
            "categories",
            "primary_category",
            "subcategories",
            "tags",
            "city",
            "city_locative_i18n",
            "meeting_point",
            "meeting_point_i18n",
            "meeting_point_address",
            "meeting_point_address_i18n",
            "activity_area",
            "activity_area_i18n",
            "languages",
            "price_gel",
            "discount_percent",
            "promo_price_gel",
            "promo_valid_until",
            "cover_image_url",
            "cover_image_position_y",
            "cover_in_gallery",
            "available_months",
            "active_seasons",
            "is_year_round",
            "options",
            "option_groups",
            "average_rating",
            "reviews_count",
        )

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_city_locative_i18n(self, obj: Experience):
        return city_locative_i18n(obj.city)

    @extend_schema_field(OpenApiTypes.INT)
    def get_cover_image_position_y(self, obj: Experience):
        return self._resolved_cover(obj).position_y

    @staticmethod
    def _resolved_cover(obj: Experience):
        """Резолв обложки один раз на объект: URL и выравнивание — два поля.

        Кешируем на инстансе, чтобы обход галереи не повторялся для каждого из них.
        """
        cached = getattr(obj, "_resolved_cover_cache", None)
        if cached is None:
            cached = get_experience_cover(obj)
            obj._resolved_cover_cache = cached
        return cached

    def get_cover_image_url(self, obj: Experience):
        # Резолв делегирован `get_experience_cover_url`, чтобы витрина и снапшот
        # сертификата понимали обложку одинаково — включая фолбэк на первое фото
        # галереи, когда обложка не задана.
        url = self._resolved_cover(obj).url or None

        if not url:
            return None

        request = self.context.get("request")
        if request:
            url = request.build_absolute_uri(url)

        return encode_media_url(url)

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_title_i18n(self, obj):
        return {
            "ru": obj.title_ru,
            "en": obj.title_en,
            "ka": obj.title_ka,
        }

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_short_description_i18n(self, obj):
        return {
            "ru": obj.short_description_ru or "",
            "en": obj.short_description_en or "",
            "ka": obj.short_description_ka or "",
        }

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_meeting_point_i18n(self, obj):
        return {
            "ru": getattr(obj, "meeting_point_ru", "") or obj.meeting_point or "",
            "en": getattr(obj, "meeting_point_en", "") or obj.meeting_point or "",
            "ka": getattr(obj, "meeting_point_ka", "") or obj.meeting_point or "",
        }

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_activity_area_i18n(self, obj):
        return {
            "ru": getattr(obj, "activity_area_ru", "") or obj.activity_area or "",
            "en": getattr(obj, "activity_area_en", "") or obj.activity_area or "",
            "ka": getattr(obj, "activity_area_ka", "") or obj.activity_area or "",
        }

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_meeting_point_address_i18n(self, obj):
        return {
            "ru": getattr(obj, "meeting_point_address_ru", "") or obj.meeting_point_address or "",
            "en": getattr(obj, "meeting_point_address_en", "") or obj.meeting_point_address or "",
            "ka": getattr(obj, "meeting_point_address_ka", "") or obj.meeting_point_address or "",
        }

    @extend_schema_field(CategoryRefSerializer(many=True))
    def get_categories(self, obj):
        category_map = {}

        if obj.primary_category_id and obj.primary_category:
            category_map[obj.primary_category_id] = obj.primary_category

        for subcategory in obj.subcategories.all():
            if subcategory.category_id and subcategory.category:
                category_map[subcategory.category_id] = subcategory.category

        return CategoryRefSerializer(category_map.values(), many=True).data

    def get_average_rating(self, obj):
        approved_reviews = self._approved_reviews(obj)
        if not approved_reviews:
            return None
        total = sum(review.rating for review in approved_reviews)
        return round(total / len(approved_reviews), 1)

    def get_reviews_count(self, obj):
        return len(self._approved_reviews(obj))

    @staticmethod
    def _approved_reviews(obj) -> list:
        """Одобренные отзывы услуги из уже загруженного prefetch.

        Отбор идёт по `reviews.all()` в Python, а не `.filter(is_approved=True)`:
        фильтр на менеджере сбрасывает префетч и уходит в БД, а `exists()` +
        `count()` внутри рейтинга плюс `count()` для числа отзывов стоили трёх
        запросов на каждую карточку каталога.
        """
        return [review for review in obj.reviews.all() if review.is_approved]

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_active_seasons(self, obj):
        return active_seasons_from_months(obj.available_months)

    @extend_schema_field(OpenApiTypes.BOOL)
    def get_is_year_round(self, obj):
        return is_year_round_from_months(obj.available_months)


class ExperienceDetailSerializer(ExperienceListItemSerializer):
    detailed_description_i18n = serializers.SerializerMethodField()
    location_description_i18n = serializers.SerializerMethodField()
    location_note_i18n = serializers.SerializerMethodField()
    meeting_point_lat = serializers.SerializerMethodField()
    meeting_point_lng = serializers.SerializerMethodField()

    options = ExperienceOptionSerializer(many=True, read_only=True)
    media = ExperienceMediaSerializer(many=True, read_only=True)
    reviews = serializers.SerializerMethodField()
    partner_legal_name = serializers.SerializerMethodField(
        help_text="Наименование продавца услуги (партнёра). Пусто, если партнёр не задан.",
    )
    partner_tax_id = serializers.SerializerMethodField(
        help_text="Идентификационный номер продавца (партнёра). Пусто, если не заполнен.",
    )
    partner_legal_address = serializers.SerializerMethodField(
        help_text=(
            "Юридический адрес (адрес регистрации) продавца. Это не адрес "
            "проведения услуги. Пусто, если не заполнен."
        ),
    )

    class Meta(ExperienceListItemSerializer.Meta):
        fields = ExperienceListItemSerializer.Meta.fields + (
            "partner_legal_name",
            "partner_tax_id",
            "partner_legal_address",
            "detailed_description",
            "detailed_description_i18n",
            "meeting_point",
            "meeting_point_address",
            "meeting_point_address_i18n",
            "activity_area",
            "meeting_point_lat",
            "meeting_point_lng",
            "location_description",
            "location_description_i18n",
            "location_note",
            "location_note_i18n",
            "meeting_place_is_venue",
            "languages",
            "includes_i18n",
            "options",
            "media",
            "reviews",
        )

    @extend_schema_field(OpenApiTypes.STR)
    def get_partner_legal_name(self, obj: Experience) -> str:
        # Оператор продаёт сертификат как раскрытый агент Партнёра, поэтому покупатель
        # должен видеть исполнителя ещё до покупки. То же наименование идёт в инвойс
        # (см. `certificates.invoice._pick_seller_name`), чтобы продавец назывался
        # одинаково до и после оплаты.
        partner = obj.partner
        return partner.legal_display_name if partner is not None else ""

    @extend_schema_field(OpenApiTypes.STR)
    def get_partner_tax_id(self, obj: Experience) -> str:
        # Преддоговорное раскрытие продавца: покупатель должен видеть до оплаты,
        # у кого он покупает (наименование + ID + юр. адрес). Данные публичны в
        # реестре предпринимателей; операционные контакты партнёра по-прежнему
        # открываются только после активации.
        partner = obj.partner
        return (partner.tax_id or "").strip() if partner is not None else ""

    @extend_schema_field(OpenApiTypes.STR)
    def get_partner_legal_address(self, obj: Experience) -> str:
        partner = obj.partner
        return (partner.legal_address or "").strip() if partner is not None else ""

    @extend_schema_field(ReviewSerializer(many=True))
    def get_reviews(self, obj: Experience):
        approved_reviews = obj.reviews.filter(is_approved=True)
        return ReviewSerializer(
            approved_reviews,
            many=True,
            context=self.context,
        ).data

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_detailed_description_i18n(self, obj):
        return {
            "ru": obj.detailed_description_ru or "",
            "en": obj.detailed_description_en or "",
            "ka": obj.detailed_description_ka or "",
        }

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_location_description_i18n(self, obj):
        return {
            "ru": obj.location_description_ru or "",
            "en": obj.location_description_en or "",
            "ka": obj.location_description_ka or "",
        }

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_location_note_i18n(self, obj):
        return {
            "ru": obj.location_note_ru or "",
            "en": obj.location_note_en or "",
            "ka": obj.location_note_ka or "",
        }

    def get_meeting_point_lat(self, obj):
        if obj.meeting_point_lat is None:
            return None
        return round(float(obj.meeting_point_lat), 2)

    def get_meeting_point_lng(self, obj):
        if obj.meeting_point_lng is None:
            return None
        return round(float(obj.meeting_point_lng), 2)


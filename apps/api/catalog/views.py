from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiResponse
from drf_spectacular.types import OpenApiTypes
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination
from django.db.models import Count, Prefetch
from django.conf import settings

from .models import (
    Category,
    City,
    Experience,
    ExperienceOption,
    ExperienceOptionGroup,
    Tag,
)
from .serializers import (
    CategorySerializer,
    CitySerializer,
    ExperienceDetailSerializer,
    ExperienceListItemSerializer,
    ReviewSubmitSerializer,
    TagSerializer,
)
from .models import Review
from .filters import ExperienceFilter


def experience_variant_prefetches():
    """Prefetch'и для комбинаций и справочника разделов.

    select_related("experience") на опциях чинит скрытый N+1: промо-цена опции
    считается от скидки родительской услуги. С двумя десятками комбинаций на
    карточку это заметно.
    """
    return (
        Prefetch(
            "options",
            queryset=ExperienceOption.objects.select_related("experience", "group_value__group"),
        ),
        Prefetch(
            "option_groups",
            queryset=ExperienceOptionGroup.objects.prefetch_related("values"),
        ),
    )


class TaxonomyPagination(PageNumberPagination):
    page_size = 100


class ExperiencePagination(PageNumberPagination):
    page_size_query_param = "page_size"
    max_page_size = 100


@extend_schema(tags=["Catalog"], summary="Список категорий")
class CategoryListAPIView(generics.ListAPIView):
    serializer_class = CategorySerializer
    pagination_class = TaxonomyPagination

    def get_queryset(self):
        return (
            Category.objects.filter(is_active=True)
            .prefetch_related("subcategories")
            .order_by("title")
        )


@extend_schema(tags=["Catalog"], summary="Детали категории")
class CategoryDetailAPIView(generics.RetrieveAPIView):
    serializer_class = CategorySerializer
    lookup_field = "slug"

    def get_queryset(self):
        return Category.objects.filter(is_active=True).prefetch_related("subcategories")


@extend_schema(tags=["Catalog"], summary="Список городов")
class CityListAPIView(generics.ListAPIView):
    serializer_class = CitySerializer

    def get_queryset(self):
        return City.objects.filter(is_active=True).order_by("title")


@extend_schema(tags=["Catalog"], summary="Список тегов")
class TagListAPIView(generics.ListAPIView):
    serializer_class = TagSerializer
    pagination_class = TaxonomyPagination

    def get_queryset(self):
        queryset = Tag.objects.order_by("sort_order", "title_ru")

        is_active = self.request.query_params.get("is_active")
        if is_active is None:
            return queryset

        if is_active.lower() in {"1", "true", "yes"}:
            return queryset.filter(is_active=True)
        if is_active.lower() in {"0", "false", "no"}:
            return queryset.filter(is_active=False)

        return queryset


@extend_schema(
    tags=["Catalog"],
    summary="Список услуг (впечатлений)",
    description="Список услуг с фильтрацией, поиском и пагинацией",
    parameters=[
        OpenApiParameter(
            name='search',
            description='Поиск по названию и описанию',
            required=False,
            type=OpenApiTypes.STR
        ),
        OpenApiParameter(
            name='categories',
            description='Фильтр по категориям (можно несколько через запятую, например: spa_relax,activities)',
            required=False,
            type=OpenApiTypes.STR
        ),
        OpenApiParameter(
            name='subcategories',
            description='Фильтр по подкатегориям (можно несколько через запятую)',
            required=False,
            type=OpenApiTypes.STR
        ),
        OpenApiParameter(
            name='tags',
            description='Фильтр по тегам (можно несколько через запятую, OR логика)',
            required=False,
            type=OpenApiTypes.STR
        ),
        OpenApiParameter(
            name='price_min',
            description='Минимальная цена (GEL)',
            required=False,
            type=OpenApiTypes.NUMBER
        ),
        OpenApiParameter(
            name='price_max',
            description='Максимальная цена (GEL)',
            required=False,
            type=OpenApiTypes.NUMBER
        ),
        OpenApiParameter(
            name='city',
            description='Город (tbilisi или batumi)',
            required=False,
            type=OpenApiTypes.STR
        ),
        OpenApiParameter(
            name='languages',
            description='Языки обслуживания (можно несколько через запятую, например: ru,en)',
            required=False,
            type=OpenApiTypes.STR
        ),
        OpenApiParameter(
            name='person_count',
            description='Количество человек (1, 2 или 3+)',
            required=False,
            type=OpenApiTypes.INT
        ),
        OpenApiParameter(
            name='availability',
            description='Сезонность на основе месяцев: year_round или seasonal',
            required=False,
            type=OpenApiTypes.STR
        ),
        OpenApiParameter(
            name='seasons',
            description='Сезоны (winter,spring,summer,autumn), вычисляются по выбранным месяцам, можно несколько через запятую',
            required=False,
            type=OpenApiTypes.STR
        ),
        OpenApiParameter(
            name='ordering',
            description='Сортировка: price, -price (по убыванию), -new (новые первыми), -reviews_count (по популярности)',
            required=False,
            type=OpenApiTypes.STR
        ),
        OpenApiParameter(
            name='page',
            description='Номер страницы (пагинация)',
            required=False,
            type=OpenApiTypes.INT
        ),
        OpenApiParameter(
            name='page_size',
            description='Размер страницы (пагинация), ограничен на уровне API',
            required=False,
            type=OpenApiTypes.INT
        ),
    ]
)
class ExperienceListAPIView(generics.ListAPIView):
    serializer_class = ExperienceListItemSerializer
    filterset_class = ExperienceFilter
    pagination_class = ExperiencePagination

    def get_queryset(self):
        queryset = (
            Experience.objects.filter(is_active=True, is_approved=True)
            # distinct=True обязателен: фильтры по комбинациям добавляют join на options,
            # и без него COUNT считал бы отзывы × комбинации (2 отзыва → 10).
            .annotate(reviews_count=Count('reviews', distinct=True))
            .prefetch_related(
                "subcategories__category",
                "tags",
                "reviews",
                # media нужен не сериализатору (в списке этого поля нет), а фолбэку
                # обложки на первое фото галереи — без префетча он бы стоил
                # по запросу на каждую карточку без обложки.
                "media",
                *experience_variant_prefetches(),
            )
            # partner — FK, он уже в select_related; в prefetch_related он стоил
            # лишнего запроса на страницу.
            .select_related("partner", "primary_category", "city")
            .order_by("-created_at")  # По умолчанию новые первыми
        )

        return queryset


@extend_schema(tags=["Catalog"], summary="Детали услуги (впечатления)")
class ExperienceDetailAPIView(generics.RetrieveAPIView):
    serializer_class = ExperienceDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return (
            Experience.objects.filter(is_active=True)
            .prefetch_related(
                "subcategories__category",
                "tags",
                "media",
                "reviews",
                *experience_variant_prefetches(),
            )
            .select_related("primary_category", "city", "partner")
        )


@extend_schema(
    tags=["Catalog"],
    summary="Отправить отзыв по сертификату",
    request=ReviewSubmitSerializer,
    responses={
        201: OpenApiResponse(description="Отзыв отправлен"),
        200: OpenApiResponse(
            description="Только демо-стенд: отзыв принят, но не сохранён (`demo_not_persisted: true`)"
        ),
        400: OpenApiResponse(description="Некорректный запрос"),
    },
)
class ReviewSubmitAPIView(APIView):
    def post(self, request):
        serializer = ReviewSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if getattr(settings, "DEMO_MODE", False):
            # Демо-стенд: отзыв посетителя не сохраняется. Сценарий «Отзыв по
            # сертификату» в демо-меню общий для всех, и первый же сохранённый
            # отзыв закрывал бы форму остальным до ночного сброса. Валидация
            # выше та же, что вне демо, — ошибки формы посетитель видит.
            return Response(
                {
                    "success": True,
                    "created": False,
                    "demo_not_persisted": True,
                },
                status=status.HTTP_200_OK,
            )

        review = Review.objects.create(
            experience=serializer.validated_data["experience"],
            activation=serializer.validated_data["activation"],
            author_name=serializer.validated_data["author_name"],
            reviewer_email=(serializer.validated_data.get("reviewer_email") or "").strip(),
            rating=serializer.validated_data["rating"],
            comment=serializer.validated_data["comment"],
            is_approved=False,
        )

        return Response(
            {
                "success": True,
                "created": True,
                "review_id": str(review.id),
            },
            status=status.HTTP_201_CREATED,
        )

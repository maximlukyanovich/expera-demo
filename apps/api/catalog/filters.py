import django_filters
from django.db.models import Q

from .models import Experience
from .seasonality import active_seasons_from_months, is_year_round_from_months


class ExperienceFilter(django_filters.FilterSet):
    """Фильтры для каталога услуг (впечатлений)"""

    # Поиск по названию и описанию
    search = django_filters.CharFilter(method='filter_search', label='Поиск')

    # Фильтр по категориям (можно выбрать несколько)
    categories = django_filters.CharFilter(method='filter_categories', label='Категории')

    # Фильтр по подкатегориям
    subcategories = django_filters.CharFilter(method='filter_subcategories', label='Подкатегории')

    # Фильтр по тегам
    tags = django_filters.CharFilter(method='filter_tags', label='Теги')

    # Диапазон цен. Значения собираются в filter_queryset вместе с количеством
    # человек — по одной комбинации, а не по денормализованной «цене от».
    price_min = django_filters.NumberFilter(method='filter_deferred', label='Цена от')
    price_max = django_filters.NumberFilter(method='filter_deferred', label='Цена до')

    # Фильтр по городу
    city = django_filters.CharFilter(method='filter_city', label='Город')

    # Фильтр по языкам обслуживания
    languages = django_filters.CharFilter(method='filter_languages', label='Языки')

    # Фильтр по количеству человек (проверка через ExperienceOption)
    person_count = django_filters.CharFilter(
        method='filter_deferred',
        label='Количество человек'
    )

    # Фильтр сезонности
    availability = django_filters.CharFilter(method='filter_availability', label='Сезонность')
    seasons = django_filters.CharFilter(method='filter_seasons', label='Сезоны')

    # Сортировка
    ordering = django_filters.OrderingFilter(
        fields=(
            ('price_gel', 'price'),
            ('created_at', 'new'),
            ('reviews_count', 'reviews_count'),
        ),
        field_labels={
            'price_gel': 'Цена',
            'created_at': 'Дата создания',
            'reviews_count': 'Количество отзывов',
        },
        label='Сортировка'
    )

    class Meta:
        model = Experience
        fields = [
            'search',
            'categories',
            'subcategories',
            'tags',
            'price_min',
            'price_max',
            'city',
            'languages',
            'person_count',
            'availability',
            'seasons',
            'ordering'
        ]

    def filter_search(self, queryset, name, value):
        """Поиск по названию и описанию (все языки)"""
        if not value:
            return queryset

        return queryset.filter(
            Q(title_ru__icontains=value) |
            Q(title_en__icontains=value) |
            Q(title_ka__icontains=value) |
            Q(short_description_ru__icontains=value) |
            Q(short_description_en__icontains=value) |
            Q(short_description_ka__icontains=value) |
            Q(detailed_description_ru__icontains=value) |
            Q(detailed_description_en__icontains=value) |
            Q(detailed_description_ka__icontains=value)
        )

    def filter_categories(self, queryset, name, value):
        """Фильтр по категориям (можно передать несколько через запятую)"""
        if not value:
            return queryset

        category_slugs = [slug.strip() for slug in value.split(',')]
        return queryset.filter(primary_category__slug__in=category_slugs).distinct()

    def filter_subcategories(self, queryset, name, value):
        """Фильтр по подкатегориям (можно передать несколько через запятую)"""
        if not value:
            return queryset

        subcategory_slugs = [slug.strip() for slug in value.split(',') if slug.strip()]
        if not subcategory_slugs:
            return queryset

        queryset = queryset.filter(subcategories__slug__in=subcategory_slugs)

        category_value = self.data.get('categories') or ''
        if category_value:
            category_slugs = [slug.strip() for slug in category_value.split(',') if slug.strip()]
            if category_slugs:
                queryset = queryset.filter(subcategories__category__slug__in=category_slugs)

        return queryset.distinct()

    def filter_languages(self, queryset, name, value):
        """Фильтр по языкам обслуживания (JSON field contains)"""
        if not value:
            return queryset

        languages = [lang.strip() for lang in value.split(',')]
        q_objects = Q()
        for lang in languages:
            q_objects |= Q(languages__contains=[lang])

        return queryset.filter(q_objects)

    def filter_tags(self, queryset, name, value):
        """Фильтр по тегам (OR по slug, через запятую)"""
        if not value:
            return queryset

        tag_slugs = [slug.strip() for slug in value.split(',') if slug.strip()]
        if not tag_slugs:
            return queryset

        return queryset.filter(tags__slug__in=tag_slugs, tags__is_active=True).distinct()

    def filter_city(self, queryset, name, value):
        """Фильтр по городу (можно передать несколько через запятую)"""
        if not value:
            return queryset

        cities = [city.strip() for city in value.split(',') if city.strip()]
        return queryset.filter(city__slug__in=cities)

    # Фильтры, которые проверяют не саму услугу, а её комбинации. Применяются
    # не по одному, а вместе — см. filter_queryset.
    DEFERRED_OPTION_FILTERS = ('price_min', 'price_max', 'person_count')

    def filter_deferred(self, queryset, name, value):
        """Значение забирает filter_queryset; здесь ничего не делаем."""
        return queryset

    @staticmethod
    def _expand_person_counts(value) -> list[int]:
        """«1,3» → [1, 3, 4, 5]: в UI «3+» — одна кнопка."""
        raw_values = str(value).split(',')
        person_counts = [int(item) for item in raw_values if item.strip().isdigit()]

        expanded = set()
        for count in person_counts:
            if count >= 3:
                expanded.update([3, 4, 5])
            else:
                expanded.add(count)
        return sorted(expanded)

    @staticmethod
    def _person_count_condition(person_counts: list[int]) -> Q:
        """Совпадение по количеству человек с учётом того, как оно задано.

        Точное число ловится вхождением в набор, «до N» — любым запросом, который
        в этот потолок помещается, а комбинация без количества («по
        договорённости») подходит всегда: свадебная фотосессия не перестаёт
        годиться оттого, что гостей трое.
        """
        smallest_requested = min(person_counts)
        return (
            Q(
                options__person_count__in=person_counts,
                options__person_count_is_upper_bound=False,
            )
            | Q(
                options__person_count__gte=smallest_requested,
                options__person_count_is_upper_bound=True,
            )
            | Q(options__person_count__isnull=True)
        )

    def _option_conditions(self) -> Q | None:
        """Условия на одну комбинацию из значений отложенных фильтров."""
        data = getattr(self.form, 'cleaned_data', None) or {}
        condition = Q()
        has_condition = False

        price_min = data.get('price_min')
        if price_min is not None:
            condition &= Q(options__price_gel__gte=price_min)
            has_condition = True

        price_max = data.get('price_max')
        if price_max is not None:
            condition &= Q(options__price_gel__lte=price_max)
            has_condition = True

        person_counts = self._expand_person_counts(data.get('person_count') or '')
        if person_counts:
            condition &= self._person_count_condition(person_counts)
            has_condition = True

        if not has_condition:
            return None

        return condition & Q(options__is_available=True)

    def filter_queryset(self, queryset):
        """Условия на комбинацию применяются одним `.filter()`.

        django-filter вызывает фильтры по очереди, каждый своим `.filter()`. Для
        обратной связи это означает отдельный JOIN на каждый вызов: «2 чел.»
        совпало бы с одной строкой комбинаций, а «от 400» — с другой, и услуга
        попала бы в выдачу, не имея ни одной комбинации, удовлетворяющей обоим
        условиям сразу. Поэтому собираем их вместе.

        Сравниваем с ценой комбинации, а не с денормализованной `price_gel`
        (это минимум по услуге): иначе прыжок с вариантами 300…1050 выпадал бы
        из фильтра «от 400», хотя четыре варианта из пяти под него подходят.
        """
        queryset = super().filter_queryset(queryset)

        conditions = self._option_conditions()
        if conditions is not None:
            queryset = queryset.filter(conditions).distinct()

        return queryset

    def filter_availability(self, queryset, name, value):
        """Сезонность: year_round | seasonal"""
        if not value:
            return queryset

        if value not in ('year_round', 'seasonal'):
            return queryset

        matching_ids = []
        for experience in queryset.only('id', 'available_months'):
            is_year_round = is_year_round_from_months(experience.available_months)
            if value == 'year_round' and is_year_round:
                matching_ids.append(experience.id)
            if value == 'seasonal' and not is_year_round:
                matching_ids.append(experience.id)

        if not matching_ids:
            return queryset.none()

        return queryset.filter(id__in=matching_ids)

    def filter_seasons(self, queryset, name, value):
        """Фильтр по сезонам (winter,spring,summer,autumn)"""
        if not value:
            return queryset

        if self.data.get('availability') == 'year_round':
            return queryset

        seasons = [item.strip() for item in value.split(',') if item.strip()]
        if not seasons:
            return queryset

        selected = set(seasons)
        matching_ids = []

        for experience in queryset.only('id', 'available_months'):
            active_seasons = set(active_seasons_from_months(experience.available_months))
            if active_seasons.intersection(selected):
                matching_ids.append(experience.id)

        if not matching_ids:
            return queryset.none()

        return queryset.filter(id__in=matching_ids)

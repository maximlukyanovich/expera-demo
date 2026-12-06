from decimal import Decimal

import pytest

from catalog.models import (
    Category,
    City,
    Experience,
    ExperienceOption,
    ExperienceOptionGroup,
    ExperienceOptionGroupValue,
    OptionGroupKind,
    Partner,
    Review,
    Tag,
)


@pytest.mark.django_db
def test_experiences_list_returns_only_active(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    Experience.objects.create(
        slug="active-1",
        title="Active 1",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
        is_approved=True,
    )
    Experience.objects.create(
        slug="inactive-1",
        title="Inactive 1",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=False,
    )

    response = client.get("/api/catalog/experiences/")

    assert response.status_code == 200
    data = response.json()
    items = data["results"] if isinstance(data, dict) and "results" in data else data
    assert len(items) == 1
    assert items[0]["slug"] == "active-1"


@pytest.mark.django_db
def test_experience_detail_by_slug(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-massage",
        title="SPA Massage",
        short_description="Desc",
        city=city,
        price_gel=Decimal("180.00"),
        cover_image_url="https://example.com/cover.jpg",
        is_active=True,
    )
    ExperienceOption.objects.create(
        experience=experience,
        person_count=1,
        duration_minutes=60,
        price_gel=Decimal("180.00"),
    )

    response = client.get("/api/catalog/experiences/spa-massage/")

    assert response.status_code == 200
    body = response.json()
    assert body["slug"] == "spa-massage"
    assert body["price_gel"] == "180.00"
    # Продолжительность живёт на комбинации, а не на услуге.
    assert body["options"][0]["duration_minutes"] == 60


@pytest.mark.django_db
def test_experience_detail_returns_meeting_point_address_i18n(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="kayak-tour",
        title="Kayak Tour",
        city=city,
        price_gel=Decimal("120.00"),
        is_active=True,
    )
    experience.meeting_point_address = "Old address"
    experience.meeting_point_address_ru = "Улица Руставели, 1"
    experience.meeting_point_address_en = "1 Rustaveli Ave"
    experience.meeting_point_address_ka = "რუსთაველის გამზირი 1"
    experience.save(update_fields=[
        "meeting_point_address",
        "meeting_point_address_ru",
        "meeting_point_address_en",
        "meeting_point_address_ka",
    ])

    response = client.get("/api/catalog/experiences/kayak-tour/")

    assert response.status_code == 200
    body = response.json()
    assert body["meeting_point_address"] == "Улица Руставели, 1"
    assert body["meeting_point_address_i18n"] == {
        "ru": "Улица Руставели, 1",
        "en": "1 Rustaveli Ave",
        "ka": "რუსთაველის გამზირი 1",
    }


@pytest.mark.django_db
def test_experience_list_returns_meeting_point_address_i18n(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="cliff-jump",
        title="Cliff jump",
        city=city,
        price_gel=Decimal("90.00"),
        is_active=True,
        is_approved=True,
    )
    experience.meeting_point_address = "Fallback address"
    experience.meeting_point_address_ru = "Тбилиси, ул. Пушкина, 10"
    experience.meeting_point_address_en = "10 Pushkin st, Tbilisi"
    experience.meeting_point_address_ka = "თბილისი, პუშკინის ქ. 10"
    experience.save(update_fields=[
        "meeting_point_address",
        "meeting_point_address_ru",
        "meeting_point_address_en",
        "meeting_point_address_ka",
    ])

    response = client.get("/api/catalog/experiences/")

    assert response.status_code == 200
    data = response.json()
    items = data["results"] if isinstance(data, dict) and "results" in data else data
    item = next(row for row in items if row["slug"] == "cliff-jump")
    assert item["meeting_point_address"] == "Тбилиси, ул. Пушкина, 10"
    assert item["meeting_point_address_i18n"] == {
        "ru": "Тбилиси, ул. Пушкина, 10",
        "en": "10 Pushkin st, Tbilisi",
        "ka": "თბილისი, პუშკინის ქ. 10",
    }


@pytest.mark.django_db
def test_categories_list_and_detail(client):
    City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    Category.objects.create(
        slug="spa",
        title="SPA",
        description="Desc",
        is_active=True,
    )
    Category.objects.create(
        slug="inactive",
        title="Inactive",
        is_active=False,
    )

    response = client.get("/api/catalog/categories/")
    assert response.status_code == 200
    data = response.json()
    items = data["results"] if isinstance(data, dict) and "results" in data else data
    assert len(items) == 1
    assert items[0]["slug"] == "spa"

    response = client.get("/api/catalog/categories/spa/")
    assert response.status_code == 200
    assert response.json()["slug"] == "spa"


@pytest.mark.django_db
def test_experiences_list_can_be_filtered_by_category(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    spa = Category.objects.create(slug="spa", title="SPA", is_active=True)
    outdoors = Category.objects.create(slug="outdoors", title="Outdoors", is_active=True)

    e1 = Experience.objects.create(
        slug="a",
        title="A",
        city=city,
        primary_category=spa,
        price_gel=Decimal("100.00"),
        is_active=True,
        is_approved=True,
    )
    e2 = Experience.objects.create(
        slug="b",
        title="B",
        city=city,
        primary_category=outdoors,
        price_gel=Decimal("120.00"),
        is_active=True,
        is_approved=True,
    )

    response = client.get("/api/catalog/experiences/?categories=spa")
    assert response.status_code == 200
    data = response.json()
    items = data["results"] if isinstance(data, dict) and "results" in data else data
    assert len(items) == 1
    assert items[0]["slug"] == "a"


@pytest.mark.django_db
def test_experiences_list_can_be_filtered_by_tags_or_logic(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    category = Category.objects.create(slug="spa", title="SPA", is_active=True)

    romantic = Tag.objects.create(
        slug="romantic",
        title_ru="Романтика",
        title_en="Romantic",
        title_ka="რომანტიკა",
        is_active=True,
        sort_order=10,
    )
    premium = Tag.objects.create(
        slug="premium",
        title_ru="Премиум",
        title_en="Premium",
        title_ka="პრემიუმ",
        is_active=True,
        sort_order=20,
    )

    first = Experience.objects.create(
        slug="with-romantic",
        title="With romantic tag",
        city=city,
        primary_category=category,
        price_gel=Decimal("100.00"),
        is_active=True,
        is_approved=True,
    )
    second = Experience.objects.create(
        slug="with-premium",
        title="With premium tag",
        city=city,
        primary_category=category,
        price_gel=Decimal("120.00"),
        is_active=True,
        is_approved=True,
    )
    third = Experience.objects.create(
        slug="without-tags",
        title="Without tags",
        city=city,
        primary_category=category,
        price_gel=Decimal("140.00"),
        is_active=True,
        is_approved=True,
    )

    first.tags.add(romantic)
    second.tags.add(premium)

    response = client.get("/api/catalog/experiences/?tags=romantic,premium")
    assert response.status_code == 200

    data = response.json()
    items = data["results"] if isinstance(data, dict) and "results" in data else data
    slugs = {item["slug"] for item in items}

    assert first.slug in slugs
    assert second.slug in slugs
    assert third.slug not in slugs


@pytest.mark.django_db
def test_tags_list_active_filter(client):
    Tag.objects.create(
        slug="romantic",
        title_ru="Романтика",
        title_en="Romantic",
        title_ka="რომანტიკა",
        is_active=True,
        sort_order=1,
    )
    Tag.objects.create(
        slug="inactive",
        title_ru="Неактивный",
        title_en="Inactive",
        title_ka="არააქტიური",
        is_active=False,
        sort_order=2,
    )

    response = client.get("/api/catalog/tags/?is_active=true")
    assert response.status_code == 200

    data = response.json()
    items = data["results"] if isinstance(data, dict) and "results" in data else data
    slugs = [item["slug"] for item in items]

    assert "romantic" in slugs
    assert "inactive" not in slugs


@pytest.mark.django_db
def test_experience_detail_returns_only_approved_reviews_and_rating(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="river-kayak",
        title="River Kayak",
        city=city,
        price_gel=Decimal("150.00"),
        is_active=True,
        is_approved=True,
    )

    Review.objects.create(
        experience=experience,
        author_name="Approved user",
        rating=5,
        comment="Great",
        is_approved=True,
    )
    Review.objects.create(
        experience=experience,
        author_name="Hidden user",
        rating=1,
        comment="Should not be visible",
        is_approved=False,
    )

    response = client.get("/api/catalog/experiences/river-kayak/")
    assert response.status_code == 200

    body = response.json()
    assert body["reviews_count"] == 1
    assert body["average_rating"] == 5.0
    assert len(body["reviews"]) == 1
    assert body["reviews"][0]["author_name"] == "Approved user"


@pytest.mark.django_db
def test_experience_list_rating_uses_only_approved_reviews(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="forest-hike",
        title="Forest Hike",
        city=city,
        price_gel=Decimal("110.00"),
        is_active=True,
        is_approved=True,
    )

    Review.objects.create(
        experience=experience,
        author_name="Approved user",
        rating=4,
        comment="Nice route",
        is_approved=True,
    )
    Review.objects.create(
        experience=experience,
        author_name="Hidden user",
        rating=1,
        comment="Should not affect rating",
        is_approved=False,
    )

    response = client.get("/api/catalog/experiences/")
    assert response.status_code == 200

    data = response.json()
    items = data["results"] if isinstance(data, dict) and "results" in data else data
    item = next(row for row in items if row["slug"] == "forest-hike")

    assert item["reviews_count"] == 1
    assert item["average_rating"] == 4.0


@pytest.mark.django_db
def test_categories_list_not_limited_by_global_page_size(client):
    for index in range(7):
        Category.objects.create(
            slug=f"cat-{index}",
            title=f"Category {index}",
            is_active=True,
        )

    response = client.get("/api/catalog/categories/")
    assert response.status_code == 200

    data = response.json()
    items = data["results"] if isinstance(data, dict) and "results" in data else data
    assert len(items) == 7


@pytest.mark.django_db
def test_tags_list_not_limited_by_global_page_size(client):
    for index in range(7):
        Tag.objects.create(
            slug=f"tag-{index}",
            title_ru=f"Тег {index}",
            title_en=f"Tag {index}",
            title_ka=f"თეგი {index}",
            is_active=True,
            sort_order=index,
        )

    response = client.get("/api/catalog/tags/?is_active=true")
    assert response.status_code == 200

    data = response.json()
    items = data["results"] if isinstance(data, dict) and "results" in data else data
    assert len(items) == 7


@pytest.mark.django_db
def test_experiences_list_supports_page_size_param(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    for index in range(7):
        Experience.objects.create(
            slug=f"exp-{index}",
            title=f"Experience {index}",
            city=city,
            price_gel=Decimal("100.00"),
            is_active=True,
            is_approved=True,
        )

    response = client.get("/api/catalog/experiences/?page_size=7")
    assert response.status_code == 200

    data = response.json()
    items = data["results"] if isinstance(data, dict) and "results" in data else data
    assert len(items) == 7


@pytest.mark.django_db
def test_experiences_list_page_size_is_capped(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    for index in range(110):
        Experience.objects.create(
            slug=f"cap-exp-{index}",
            title=f"Experience {index}",
            city=city,
            price_gel=Decimal("100.00"),
            is_active=True,
            is_approved=True,
        )

    response = client.get("/api/catalog/experiences/?page_size=1000")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, dict)
    assert data["count"] == 110
    assert len(data["results"]) == 100


def _partner_experience(partner, slug="disclosed-exp"):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug,
        title="Spa day",
        city=city,
        price_gel=Decimal("150.00"),
        is_active=True,
        is_approved=True,
        partner=partner,
    )


@pytest.mark.django_db
def test_experience_detail_discloses_partner_legal_name(client):
    """Покупатель должен видеть продавца услуги до оплаты (раскрытый агент)."""
    partner = Partner.objects.create(
        name="Acme Spa", email="p@example.com", legal_name="ИП Иванов И. И.",
        tax_id="304987654", legal_address="Тбилиси, ул. Пример, 1",
    )
    _partner_experience(partner)

    response = client.get("/api/catalog/experiences/disclosed-exp/")

    assert response.status_code == 200
    payload = response.json()
    assert payload["partner_legal_name"] == "ИП Иванов И. И."
    assert payload["partner_tax_id"] == "304987654"
    assert payload["partner_legal_address"] == "Тбилиси, ул. Пример, 1"


@pytest.mark.django_db
def test_experience_detail_partner_legal_name_falls_back_to_name(client):
    partner = Partner.objects.create(name="Beta Spa", email="p2@example.com")
    _partner_experience(partner, slug="fallback-exp")

    response = client.get("/api/catalog/experiences/fallback-exp/")

    assert response.json()["partner_legal_name"] == "Beta Spa"


@pytest.mark.django_db
def test_experience_detail_partner_legal_name_empty_without_partner(client):
    _partner_experience(None, slug="partnerless-exp")

    response = client.get("/api/catalog/experiences/partnerless-exp/")

    assert response.json()["partner_legal_name"] == ""


def _variant_experience(slug="ceramics"):
    """Услуга со всеми тремя осями: 2 количества × 2 продолжительности × 2 формата."""
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug=slug,
        title="Ceramics",
        city=city,
        price_gel=Decimal("0"),
        is_active=True,
        is_approved=True,
    )
    group = ExperienceOptionGroup.objects.create(
        experience=experience,
        kind=OptionGroupKind.FORMAT,
        slug="format",
    )
    values = [
        ExperienceOptionGroupValue.objects.create(
            group=group,
            slug=slug_,
            title=title,
            title_ru=title,
            title_en=title_en,
            title_ka=title_ka,
            sort_order=index,
        )
        for index, (slug_, title, title_en, title_ka) in enumerate([
            ("hand", "Лепка руками", "Hand building", "ხელით ძერწვა"),
            ("wheel", "Гончарный круг", "Pottery wheel", "ჭურჭლის ბორბალი"),
        ])
    ]

    price = 300
    for person_count in (1, 2):
        for duration in (120, 180):
            for value in values:
                price += 10
                ExperienceOption.objects.create(
                    experience=experience,
                    person_count=person_count,
                    duration_minutes=duration,
                    group_value=value,
                    price_gel=Decimal(price),
                )

    return experience, group, values


@pytest.mark.django_db
def test_experience_detail_exposes_option_groups(client):
    _variant_experience()

    body = client.get("/api/catalog/experiences/ceramics/").json()

    assert len(body["option_groups"]) == 1
    group = body["option_groups"][0]
    assert group["kind"] == "format"
    assert group["slug"] == "format"
    assert [value["slug"] for value in group["values"]] == ["hand", "wheel"]
    assert group["values"][1]["title_i18n"]["ka"] == "ჭურჭლის ბორბალი"


@pytest.mark.django_db
def test_experience_option_carries_all_axes(client):
    _, _, values = _variant_experience()

    body = client.get("/api/catalog/experiences/ceramics/").json()

    assert len(body["options"]) == 8
    first = body["options"][0]
    assert first["person_count"] == 1
    assert first["duration_minutes"] == 120
    assert first["group_value_id"] in {str(value.id) for value in values}


@pytest.mark.django_db
def test_option_groups_are_empty_without_variability(client):
    """Услуга без разделов отдаёт пустой список, а не null."""
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="plain", title="Plain", city=city, price_gel=Decimal("100"), is_active=True
    )
    ExperienceOption.objects.create(experience=experience, person_count=1, price_gel=Decimal("100"))

    body = client.get("/api/catalog/experiences/plain/").json()

    assert body["option_groups"] == []
    assert body["options"][0]["duration_minutes"] is None
    assert body["options"][0]["group_value_id"] is None


@pytest.mark.django_db
def test_person_count_filter_does_not_duplicate_experience(client):
    """Восемь комбинаций на услугу не должны размножить её в выдаче.

    Держится на .distinct() в фильтре: без него join по опциям вернул бы
    услугу столько раз, сколько у неё подходящих комбинаций.
    """
    _variant_experience()

    body = client.get("/api/catalog/experiences/?person_count=2").json()

    items = body["results"] if isinstance(body, dict) and "results" in body else body
    assert len(items) == 1


@pytest.mark.django_db
def test_experience_detail_does_not_scale_queries_with_variants(
    client, django_assert_max_num_queries
):
    """Prefetch'и держат число запросов постоянным при росте числа комбинаций."""
    _variant_experience()

    with django_assert_max_num_queries(12):
        client.get("/api/catalog/experiences/ceramics/")


@pytest.mark.django_db
def test_price_filter_matches_any_available_combination(client):
    """Фильтр цены смотрит на комбинации, а не на денормализованную «цену от».

    У услуги варианты 300…1050. По «цене от» (300) фильтр «от 400» отсекал бы
    её целиком, хотя большинство вариантов под него подходят.
    """
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="skydive", title="Skydive", city=city, price_gel=Decimal("300"),
        is_active=True, is_approved=True,
    )
    for person_count, price in ((1, "300"), (2, "550"), (3, "700")):
        ExperienceOption.objects.create(
            experience=experience, person_count=person_count, price_gel=Decimal(price)
        )

    def slugs(query):
        body = client.get(f"/api/catalog/experiences/?{query}").json()
        items = body["results"] if isinstance(body, dict) and "results" in body else body
        return [item["slug"] for item in items]

    assert "skydive" in slugs("price_min=400")
    assert "skydive" in slugs("price_max=400")
    assert "skydive" in slugs("price_min=500&price_max=600")
    # Ни одна комбинация не попадает в диапазон.
    assert "skydive" not in slugs("price_min=1500")
    assert "skydive" not in slugs("price_min=310&price_max=540")


@pytest.mark.django_db
def test_price_and_person_count_must_match_the_same_combination(client):
    """Оба условия должны выполняться на одной строке, а не на разных.

    Раздельные `.filter()` создали бы два join'а: «2 чел.» совпало бы с дешёвой
    комбинацией, «от 500» — с дорогой, и услуга попала бы в выдачу зря.
    """
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="two-axis", title="Two axis", city=city, price_gel=Decimal("100"),
        is_active=True, is_approved=True,
    )
    ExperienceOption.objects.create(experience=experience, person_count=2, price_gel=Decimal("100"))
    ExperienceOption.objects.create(experience=experience, person_count=1, price_gel=Decimal("900"))

    body = client.get("/api/catalog/experiences/?person_count=2&price_min=500").json()
    items = body["results"] if isinstance(body, dict) and "results" in body else body

    assert [item["slug"] for item in items] == []


@pytest.mark.django_db
def test_unavailable_combination_does_not_satisfy_the_price_filter(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="sold-out-tier", title="Sold out tier", city=city, price_gel=Decimal("100"),
        is_active=True, is_approved=True,
    )
    ExperienceOption.objects.create(experience=experience, person_count=1, price_gel=Decimal("100"))
    ExperienceOption.objects.create(
        experience=experience, person_count=2, price_gel=Decimal("900"), is_available=False
    )

    body = client.get("/api/catalog/experiences/?price_min=500").json()
    items = body["results"] if isinstance(body, dict) and "results" in body else body

    assert [item["slug"] for item in items] == []


@pytest.mark.django_db
def test_combination_filter_does_not_inflate_reviews_count_annotation(client):
    """Join по комбинациям умножал бы COUNT(reviews) на число комбинаций.

    В ответ `reviews_count` считается отдельно, но аннотация используется для
    сортировки — раздутая ломала бы порядок «по количеству отзывов».
    """
    from django.db.models import Count

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="reviewed", title="Reviewed", city=city, price_gel=Decimal("100"),
        is_active=True, is_approved=True,
    )
    for person_count in (1, 2, 3):
        ExperienceOption.objects.create(
            experience=experience, person_count=person_count, price_gel=Decimal("100")
        )
    for author in ("Анна", "Георгий"):
        Review.objects.create(experience=experience, author_name=author, rating=5, is_approved=True)

    from catalog.views import ExperienceListAPIView

    queryset = (
        ExperienceListAPIView().get_queryset()
        .filter(slug="reviewed", options__is_available=True)
        .distinct()
    )

    assert queryset.first().reviews_count == 2

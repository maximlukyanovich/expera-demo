"""Вертикальное выравнивание кадрирования обложки и фотографий.

Кадрирование везде идёт по центру, и у вертикального кадра в широкой рамке
остаётся середина вместо значимой части. Выравнивание задаётся в тех же
координатах, что у CSS `object-position`: 0 — верх, 50 — центр, 100 — низ.
"""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import connection
from django.test.utils import CaptureQueriesContext

from catalog.models import City, Experience, ExperienceMedia
from catalog.utils import get_experience_cover, get_experience_cover_url


def _make_experience(slug: str, **kwargs) -> Experience:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug,
        title=f"Experience {slug}",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
        is_approved=True,
        **kwargs,
    )


def _add_photo(experience: Experience, name: str, order: int = 0, position_y: int = 50):
    return ExperienceMedia.objects.create(
        experience=experience,
        media_type="photo",
        file=f"experiences/2026/08/{name}",
        order=order,
        image_position_y=position_y,
    )


@pytest.mark.django_db
def test_position_defaults_to_center():
    experience = _make_experience("default-position")
    photo = _add_photo(experience, "photo.jpg", position_y=50)

    assert experience.cover_image_position_y == 50
    assert photo.image_position_y == 50


def _clean_position(model, field_name: str, value):
    """Валидация одного поля: `full_clean()` потянул бы всю карточку услуги."""
    return model._meta.get_field(field_name).clean(value, None)


def test_position_accepts_the_whole_range():
    for value in (0, 50, 100):
        assert _clean_position(Experience, "cover_image_position_y", value) == value
        assert _clean_position(ExperienceMedia, "image_position_y", value) == value


def test_position_above_hundred_is_rejected():
    with pytest.raises(ValidationError):
        _clean_position(Experience, "cover_image_position_y", 101)

    with pytest.raises(ValidationError):
        _clean_position(ExperienceMedia, "image_position_y", 101)


def test_negative_position_is_rejected():
    """Нижнюю границу держит сам тип поля."""
    with pytest.raises(ValidationError):
        _clean_position(Experience, "cover_image_position_y", -1)


@pytest.mark.django_db
def test_own_position_used_for_uploaded_cover():
    experience = _make_experience(
        "own-cover",
        cover_image_url="https://example.com/cover.jpg",
        cover_image_position_y=20,
    )
    _add_photo(experience, "gallery.jpg", position_y=80)

    cover = get_experience_cover(experience)

    assert cover.url == "https://example.com/cover.jpg"
    assert cover.position_y == 20


@pytest.mark.django_db
def test_fallback_takes_the_position_of_that_photo():
    """Главный случай: подставили фото — берём выравнивание этого фото.

    Иначе редактор настраивает кадр у фотографии, а карточка каталога кадрирует
    её по настройке услуги, к которой эта фотография отношения не имеет.
    """
    experience = _make_experience("fallback-position", cover_image_position_y=90)
    _add_photo(experience, "first.jpg", order=0, position_y=15)
    _add_photo(experience, "second.jpg", order=1, position_y=70)

    cover = get_experience_cover(experience)

    assert cover.url.endswith("first.jpg")
    assert cover.position_y == 15


@pytest.mark.django_db
def test_fallback_position_follows_gallery_order():
    experience = _make_experience("fallback-order")
    _add_photo(experience, "created-first.jpg", order=5, position_y=10)
    _add_photo(experience, "created-second.jpg", order=1, position_y=95)

    assert get_experience_cover(experience).position_y == 95


@pytest.mark.django_db
def test_no_image_at_all_returns_center():
    cover = get_experience_cover(_make_experience("nothing"))

    assert cover.url == ""
    assert cover.position_y == 50


@pytest.mark.django_db
def test_url_helper_still_behaves_as_before():
    """Обёртку зовут снапшот сертификата, админка и платежи — она не должна меняться."""
    with_cover = _make_experience("legacy-url", cover_image_url="https://example.com/a.jpg")
    with_photo = _make_experience("with-photo")
    _add_photo(with_photo, "photo.jpg")
    empty = _make_experience("empty")

    assert get_experience_cover_url(with_cover) == "https://example.com/a.jpg"
    assert get_experience_cover_url(with_photo).endswith("photo.jpg")
    assert get_experience_cover_url(empty) == ""


@pytest.mark.django_db
def test_catalog_list_serves_effective_position(client):
    experience = _make_experience("list-position", cover_image_position_y=90)
    _add_photo(experience, "list-photo.jpg", position_y=25)

    response = client.get("/api/catalog/experiences/")

    assert response.status_code == 200
    payload = response.json()
    items = payload["results"] if isinstance(payload, dict) and "results" in payload else payload
    item = next(entry for entry in items if entry["slug"] == experience.slug)
    # Обложки нет — приехало фото, значит и выравнивание должно быть его.
    assert item["cover_image_position_y"] == 25


@pytest.mark.django_db
def test_detail_serves_position_per_photo(client):
    experience = _make_experience("detail-position")
    _add_photo(experience, "first.jpg", order=0, position_y=10)
    _add_photo(experience, "second.jpg", order=1, position_y=90)

    response = client.get(f"/api/catalog/experiences/{experience.slug}/")

    assert response.status_code == 200
    payload = response.json()
    photos = [m for m in payload["media"] if m["media_type"] == "photo"]
    assert [photo["image_position_y"] for photo in photos] == [10, 90]
    assert payload["cover_image_position_y"] == 10


@pytest.mark.django_db
def test_catalog_list_position_does_not_add_queries(client):
    """Выравнивание читается из того же префетча, что и URL."""
    _add_photo(_make_experience("q-1"), "photo-1.jpg")

    with CaptureQueriesContext(connection) as single:
        assert client.get("/api/catalog/experiences/").status_code == 200
    baseline = len(single.captured_queries)

    for index in range(2, 6):
        _add_photo(_make_experience(f"q-{index}"), f"photo-{index}.jpg")

    with CaptureQueriesContext(connection) as many:
        assert client.get("/api/catalog/experiences/").status_code == 200

    assert len(many.captured_queries) == baseline

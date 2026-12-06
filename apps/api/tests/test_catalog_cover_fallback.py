"""Фолбэк обложки услуги на первое фото галереи.

Обложка (`cover_image` / legacy `cover_image_url`) заполняется не всегда, а фото
партнёр загружает почти всегда. Пока фолбэка не было, такая услуга показывала в
каталоге заглушку, хотя картинки у неё есть.
"""

from decimal import Decimal

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from catalog.models import City, Experience, ExperienceMedia
from catalog.utils import get_experience_cover_url


def _make_experience(slug: str, **kwargs) -> Experience:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug,
        title=slug.replace("-", " ").title(),
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
        is_approved=True,
        **kwargs,
    )


def _add_photo(experience: Experience, name: str, order: int = 0) -> ExperienceMedia:
    return ExperienceMedia.objects.create(
        experience=experience,
        media_type="photo",
        file=f"experiences/2026/08/{name}",
        order=order,
    )


@pytest.mark.django_db
def test_cover_falls_back_to_first_photo_when_not_set():
    experience = _make_experience("no-cover-with-photos")
    _add_photo(experience, "first.jpg", order=0)
    _add_photo(experience, "second.jpg", order=1)

    assert get_experience_cover_url(experience) == "/media/experiences/2026/08/first.jpg"


@pytest.mark.django_db
def test_cover_fallback_respects_gallery_order():
    """«Первое фото» — первый слайд галереи, а не первая созданная запись."""
    experience = _make_experience("cover-order")
    _add_photo(experience, "created-first.jpg", order=5)
    _add_photo(experience, "created-second.jpg", order=1)

    assert get_experience_cover_url(experience) == "/media/experiences/2026/08/created-second.jpg"


@pytest.mark.django_db
def test_explicit_cover_wins_over_photos():
    experience = _make_experience(
        "explicit-cover",
        cover_image_url="https://example.com/cover.jpg",
    )
    _add_photo(experience, "gallery.jpg")

    assert get_experience_cover_url(experience) == "https://example.com/cover.jpg"


@pytest.mark.django_db
def test_video_is_not_used_as_cover():
    """Кадр из видео взять неоткуда — услуга без фото остаётся без обложки."""
    experience = _make_experience("video-only")
    ExperienceMedia.objects.create(
        experience=experience,
        media_type="video",
        file="experiences/2026/08/clip.mp4",
        order=0,
    )

    assert get_experience_cover_url(experience) == ""


@pytest.mark.django_db
def test_no_cover_and_no_media_returns_empty():
    experience = _make_experience("nothing-at-all")

    assert get_experience_cover_url(experience) == ""


@pytest.mark.django_db
def test_catalog_list_serves_first_photo_as_cover(client):
    experience = _make_experience("list-fallback")
    _add_photo(experience, "list-first.jpg", order=0)

    response = client.get("/api/catalog/experiences/")

    assert response.status_code == 200
    payload = response.json()
    items = payload["results"] if isinstance(payload, dict) and "results" in payload else payload
    item = next(entry for entry in items if entry["slug"] == experience.slug)
    assert item["cover_image_url"].endswith("/media/experiences/2026/08/list-first.jpg")


@pytest.mark.django_db
def test_detail_cover_matches_first_media_url(client):
    """URL обложки и URL того же фото в `media` обязаны совпадать побайтово.

    Галерея на детальной странице дедуплицирует слайды по строке `src`: если
    сериализаторы соберут один и тот же файл по-разному, первое фото задвоится.
    """
    experience = _make_experience("detail-fallback")
    _add_photo(experience, "detail-first.jpg", order=0)
    _add_photo(experience, "detail-second.jpg", order=1)

    response = client.get(f"/api/catalog/experiences/{experience.slug}/")

    assert response.status_code == 200
    payload = response.json()
    photos = [m for m in payload["media"] if m["media_type"] == "photo"]
    assert payload["cover_image_url"] == photos[0]["file_url"]


@pytest.mark.django_db
def test_catalog_list_does_not_query_per_card(client):
    """Список каталога не должен ходить в БД за каждой карточкой.

    Сериализатор читает и галерею (фолбэк обложки), и отзывы (рейтинг, счётчик) —
    обе связи обязаны приезжать префетчем. Считаем запросы на одной карточке,
    затем повторяем на пяти: число должно совпасть. Сверяться с фиксированным
    значением было бы хрупко — оно меняется от любой правки соседних префетчей.
    """
    _add_photo(_make_experience("n-plus-one-1"), "photo-1.jpg")

    with CaptureQueriesContext(connection) as single:
        assert client.get("/api/catalog/experiences/").status_code == 200
    baseline = len(single.captured_queries)

    for index in range(2, 6):
        _add_photo(_make_experience(f"n-plus-one-{index}"), f"photo-{index}.jpg")

    with CaptureQueriesContext(connection) as many:
        assert client.get("/api/catalog/experiences/").status_code == 200

    assert len(many.captured_queries) == baseline

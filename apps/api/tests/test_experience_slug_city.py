"""Тесты слага впечатления с суффиксом города (миграция 0043 и виджет города)."""
from __future__ import annotations

import importlib
from decimal import Decimal

import pytest
from django.apps import apps as global_apps

from catalog.models import Category, City, Experience


@pytest.fixture()
def mig():
    return importlib.import_module("catalog.migrations.0043_backfill_experience_slug_city")


def _experience(slug: str, *, city: City, title: str = "Test") -> Experience:
    category, _ = Category.objects.get_or_create(slug="test-cat", defaults={"title": "Test"})
    return Experience.objects.create(
        slug=slug,
        title=title,
        title_en=title,
        city=city,
        primary_category=category,
        price_gel=Decimal("100.00"),
        meeting_point_address="Test st. 1",
    )


@pytest.mark.django_db
def test_backfill_appends_city_slug(mig):
    """К слагу дописывается слаг города."""
    tbilisi, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = _experience("yacht-tour", city=tbilisi)

    mig.add_city_suffix(global_apps, None)

    experience.refresh_from_db()
    assert experience.slug == "yacht-tour-tbilisi"


@pytest.mark.django_db
def test_backfill_is_idempotent(mig):
    """Повторная накатка не дублирует суффикс."""
    batumi, _ = City.objects.get_or_create(slug="batumi", defaults={"title": "Batumi"})
    experience = _experience("yacht-tour", city=batumi)

    mig.add_city_suffix(global_apps, None)
    mig.add_city_suffix(global_apps, None)

    experience.refresh_from_db()
    assert experience.slug == "yacht-tour-batumi"


@pytest.mark.django_db
def test_backfill_resolves_collisions(mig):
    """Совпадение слагов после дописывания разводится числовым хвостом."""
    tbilisi, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    first = _experience("yacht-tour", city=tbilisi)
    second = _experience("yacht-tour-tbilisi", city=tbilisi)

    mig.add_city_suffix(global_apps, None)

    first.refresh_from_db()
    second.refresh_from_db()
    # Второй уже с суффиксом — его не трогаем, первый уходит на «-2».
    assert second.slug == "yacht-tour-tbilisi"
    assert first.slug == "yacht-tour-tbilisi-2"


@pytest.mark.django_db
def test_backfill_keeps_slug_within_max_length(mig):
    """Слаг остаётся в пределах 50 символов (SlugField)."""
    tbilisi, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    long_slug = "a" * 48
    experience = _experience(long_slug, city=tbilisi)

    mig.add_city_suffix(global_apps, None)

    experience.refresh_from_db()
    assert len(experience.slug) <= 50
    assert experience.slug.endswith("-tbilisi")


@pytest.mark.django_db
def test_reverse_strips_city_suffix(mig):
    """Обратная миграция возвращает слаг без суффикса города."""
    tbilisi, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = _experience("yacht-tour", city=tbilisi)

    mig.add_city_suffix(global_apps, None)
    mig.strip_city_suffix(global_apps, None)

    experience.refresh_from_db()
    assert experience.slug == "yacht-tour"


@pytest.mark.django_db
def test_city_select_exposes_slug_in_option():
    """Виджет города отдаёт слаг в `data-slug` — из него скрипт собирает слаг впечатления."""
    from catalog.admin import CitySlugSelect

    City.objects.get_or_create(slug="kutaisi", defaults={"title": "Kutaisi"})
    field = Experience._meta.get_field("city").formfield(widget=CitySlugSelect)

    html = field.widget.render("city", None)

    assert 'data-slug="kutaisi"' in html

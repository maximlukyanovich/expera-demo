from decimal import Decimal

import pytest

from catalog.models import City, Experience, ExperienceOption


@pytest.mark.django_db
def test_experience_price_defaults_to_zero_without_options():
    city, _ = City.objects.get_or_create(slug="price-sync-city", defaults={"title": "PS"})
    experience = Experience.objects.create(slug="price-sync-xp", title="XP", city=city)
    assert experience.price_gel == Decimal("0")


@pytest.mark.django_db
def test_experience_price_denormalises_to_cheapest_option():
    city, _ = City.objects.get_or_create(slug="price-sync-city", defaults={"title": "PS"})
    experience = Experience.objects.create(slug="price-sync-cheap", title="XP", city=city)

    ExperienceOption.objects.create(experience=experience, person_count=1, price_gel=Decimal("300"))
    experience.refresh_from_db()
    assert experience.price_gel == Decimal("300")

    ExperienceOption.objects.create(experience=experience, person_count=2, price_gel=Decimal("500"))
    experience.refresh_from_db()
    assert experience.price_gel == Decimal("300")


@pytest.mark.django_db
def test_legacy_promo_price_is_cleared_on_option_sync():
    city, _ = City.objects.get_or_create(slug="price-sync-city", defaults={"title": "PS"})
    experience = Experience.objects.create(
        slug="price-sync-promo",
        title="XP",
        city=city,
        promo_price_gel=Decimal("199"),
    )
    ExperienceOption.objects.create(experience=experience, person_count=1, price_gel=Decimal("250"))
    experience.refresh_from_db()
    assert experience.promo_price_gel is None
    assert experience.price_gel == Decimal("250")


@pytest.mark.django_db
def test_price_recalculates_on_option_delete():
    city, _ = City.objects.get_or_create(slug="price-sync-city", defaults={"title": "PS"})
    experience = Experience.objects.create(slug="price-sync-del", title="XP", city=city)
    cheap = ExperienceOption.objects.create(experience=experience, person_count=1, price_gel=Decimal("100"))
    ExperienceOption.objects.create(experience=experience, person_count=2, price_gel=Decimal("400"))
    experience.refresh_from_db()
    assert experience.price_gel == Decimal("100")

    cheap.delete()
    experience.refresh_from_db()
    assert experience.price_gel == Decimal("400")


@pytest.mark.django_db
def test_unavailable_options_excluded_from_price():
    city, _ = City.objects.get_or_create(slug="price-sync-city", defaults={"title": "PS"})
    experience = Experience.objects.create(slug="price-sync-unavail", title="XP", city=city)
    ExperienceOption.objects.create(
        experience=experience, person_count=1, price_gel=Decimal("100"), is_available=False,
    )
    ExperienceOption.objects.create(
        experience=experience, person_count=2, price_gel=Decimal("400"), is_available=True,
    )
    experience.refresh_from_db()
    assert experience.price_gel == Decimal("400")

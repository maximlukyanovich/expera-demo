"""Город в форме «где» приезжает из базы, а не собирается правилом на фронте.

Раньше названия городов жили в трёх несогласованных копиях (два неймспейса
фронтовых переводов и словарь для SEO), а грузинская форма строилась правилом
`{название}-ში` — оно даёт `ბათუმი-ში` вместо `ბათუმში` и для части топонимов
неверно в принципе.
"""

from decimal import Decimal

import pytest
from django.urls import reverse

from catalog.models import City, Experience


@pytest.mark.django_db
def test_migration_filled_the_existing_cities():
    """Города каталога уже должны быть заполнены — data-миграцией, не руками."""
    tbilisi = City.objects.get(slug="tbilisi")
    batumi = City.objects.get(slug="batumi")

    assert tbilisi.title_locative_ru == "в Тбилиси"
    assert tbilisi.title_locative_en == "in Tbilisi"
    assert tbilisi.title_locative_ka == "თბილისში"
    # Гард на возврат правила «отбросить окончание + -ში».
    assert batumi.title_locative_ka == "ბათუმში"


@pytest.mark.django_db
def test_catalog_card_carries_the_locative(client):
    city = City.objects.get(slug="batumi")
    Experience.objects.create(
        slug="locative-probe",
        title="Wedding photo session",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
        is_approved=True,
    )

    response = client.get(reverse("experience-list"), {"city": "batumi"})

    assert response.status_code == 200
    card = next(item for item in response.json()["results"] if item["slug"] == "locative-probe")
    assert card["city"] == "batumi"
    assert card["city_locative_i18n"] == {
        "ru": "в Батуми",
        "en": "in Batumi",
        "ka": "ბათუმში",
    }


@pytest.mark.django_db
def test_missing_translation_stays_empty_instead_of_falling_back_to_russian(client):
    """Пустой перевод не подменяем русским: «в Батуми» в грузинском заголовке хуже,
    чем заголовок без города. modeltranslation по умолчанию поступает наоборот.
    """
    city = City.objects.create(
        slug="mtskheta",
        title="Mtskheta",
        title_locative_ru="в Мцхете",
    )
    Experience.objects.create(
        slug="locative-partial",
        title="Old capital tour",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
        is_approved=True,
    )

    response = client.get(reverse("experience-list"), {"city": "mtskheta"})

    card = next(item for item in response.json()["results"] if item["slug"] == "locative-partial")
    assert card["city_locative_i18n"] == {"ru": "в Мцхете", "en": "", "ka": ""}


@pytest.mark.django_db
def test_detail_page_gets_the_same_field(client):
    city = City.objects.get(slug="tbilisi")
    experience = Experience.objects.create(
        slug="locative-detail",
        title="City walk",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
        is_approved=True,
    )

    response = client.get(reverse("experience-detail", kwargs={"slug": experience.slug}))

    assert response.status_code == 200
    assert response.json()["city_locative_i18n"]["ka"] == "თბილისში"

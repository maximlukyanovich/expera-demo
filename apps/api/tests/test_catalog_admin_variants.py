from decimal import Decimal

import pytest
from django.forms.models import inlineformset_factory
from django.urls import reverse

from catalog.admin import ExperienceOptionInlineFormSet
from catalog.models import (
    City,
    Experience,
    ExperienceOption,
    ExperienceOptionGroup,
    ExperienceOptionGroupValue,
    OptionGroupKind,
)


OPTION_FIELDS = ("person_count", "duration_minutes", "group_value", "price_gel", "is_available")


def make_experience(slug="ceramics"):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug,
        title=f"Experience {slug}",
        city=city,
        price_gel=Decimal("0"),
        is_active=True,
    )


def make_values(experience, slugs=("hand", "wheel")):
    group = ExperienceOptionGroup.objects.create(
        experience=experience,
        kind=OptionGroupKind.FORMAT,
        slug="format",
    )
    return [
        ExperienceOptionGroupValue.objects.create(
            group=group, slug=slug, title=slug, sort_order=index
        )
        for index, slug in enumerate(slugs)
    ]


def build_formset(experience, rows):
    """Собирает инлайн-формсет опций из списка словарей-строк."""
    FormSet = inlineformset_factory(
        Experience,
        ExperienceOption,
        formset=ExperienceOptionInlineFormSet,
        fields=OPTION_FIELDS,
        extra=0,
        can_delete=True,
    )

    data = {
        "options-TOTAL_FORMS": str(len(rows)),
        "options-INITIAL_FORMS": "0",
        "options-MIN_NUM_FORMS": "0",
        "options-MAX_NUM_FORMS": "1000",
    }
    for index, row in enumerate(rows):
        for field, value in row.items():
            data[f"options-{index}-{field}"] = "" if value is None else str(value)

    return FormSet(data, instance=experience)


@pytest.mark.django_db
def test_formset_rejects_duplicate_combination():
    """Условные ограничения невидимы штатной валидации — ловим сами."""
    experience = make_experience()

    formset = build_formset(experience, [
        {"person_count": 2, "duration_minutes": 120, "price_gel": "320", "is_available": "on"},
        {"person_count": 2, "duration_minutes": 120, "price_gel": "400", "is_available": "on"},
    ])

    assert formset.is_valid() is False
    assert "повторяется" in " ".join(formset.non_form_errors())


@pytest.mark.django_db
def test_formset_accepts_distinct_combinations():
    experience = make_experience()

    formset = build_formset(experience, [
        {"person_count": 2, "duration_minutes": 120, "price_gel": "320", "is_available": "on"},
        {"person_count": 2, "duration_minutes": 180, "price_gel": "430", "is_available": "on"},
    ])

    assert formset.is_valid() is True, formset.errors


@pytest.mark.django_db
def test_formset_rejects_half_filled_duration_axis():
    """Ось, заполненная не у всех строк, даёт каскад с дырами."""
    experience = make_experience()

    formset = build_formset(experience, [
        {"person_count": 1, "duration_minutes": 120, "price_gel": "160", "is_available": "on"},
        {"person_count": 2, "duration_minutes": None, "price_gel": "320", "is_available": "on"},
    ])

    assert formset.is_valid() is False
    assert "у всех" in " ".join(formset.non_form_errors())


@pytest.mark.django_db
def test_formset_rejects_group_value_of_another_experience():
    experience = make_experience("ceramics")
    other_values = make_values(make_experience("pottery"))

    formset = build_formset(experience, [
        {
            "person_count": 2,
            "duration_minutes": 120,
            "group_value": other_values[0].pk,
            "price_gel": "320",
            "is_available": "on",
        },
    ])

    assert formset.is_valid() is False


@pytest.mark.django_db
def test_experience_change_form_renders_translated_inlines(admin_client, settings):
    """Переводимых инлайнов в проекте раньше не было — проверяем, что форма жива."""
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
    experience = make_experience()
    values = make_values(experience)
    ExperienceOption.objects.create(
        experience=experience,
        person_count=2,
        duration_minutes=120,
        group_value=values[0],
        price_gel=Decimal("320"),
    )

    url = reverse("admin:catalog_experience_change", args=[experience.pk])
    response = admin_client.get(url)

    assert response.status_code == 200
    content = response.content.decode()
    assert "Разделы выбора" in content
    assert "Сгенерировать комбинации" in content


@pytest.mark.django_db
def test_option_group_value_choices_are_limited_to_current_experience(admin_client, settings):
    """По умолчанию в select попали бы значения всех услуг в базе."""
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
    experience = make_experience("ceramics")
    make_values(experience, ("hand",))
    foreign_values = make_values(make_experience("pottery"), ("massage",))

    url = reverse("admin:catalog_experience_change", args=[experience.pk])
    content = admin_client.get(url).content.decode()

    assert str(foreign_values[0].pk) not in content


@pytest.mark.django_db
def test_generate_combinations_creates_only_missing(admin_client):
    experience = make_experience()
    values = make_values(experience)
    # Одна комбинация уже заведена руками — её цену трогать нельзя.
    existing = ExperienceOption.objects.create(
        experience=experience,
        person_count=1,
        duration_minutes=120,
        group_value=values[0],
        price_gel=Decimal("160"),
        is_available=True,
    )

    url = reverse("admin:catalog_experience_generate_combinations", args=[experience.pk])
    response = admin_client.post(url, {
        "person_counts": ["1", "2"],
        "durations": "120, 180",
        "group_values": [str(value.pk) for value in values],
        "base_price": "0",
    })

    assert response.status_code == 302
    # 2 количества × 2 продолжительности × 2 формата = 8, одна уже была.
    assert experience.options.count() == 8

    existing.refresh_from_db()
    assert existing.price_gel == Decimal("160")
    assert existing.is_available is True

    # Новые строки выключены: комбинация без цены не должна попасть в каталог.
    assert experience.options.filter(is_available=False).count() == 7


@pytest.mark.django_db
def test_generate_combinations_is_idempotent(admin_client):
    experience = make_experience()

    url = reverse("admin:catalog_experience_generate_combinations", args=[experience.pk])
    payload = {"person_counts": ["1", "2"], "durations": "120", "base_price": "0"}

    admin_client.post(url, payload)
    admin_client.post(url, payload)

    assert experience.options.count() == 2


@pytest.mark.django_db
def test_generate_combinations_without_axes_creates_person_rows(admin_client):
    experience = make_experience()

    url = reverse("admin:catalog_experience_generate_combinations", args=[experience.pk])
    admin_client.post(url, {"person_counts": ["1", "2", "3"], "durations": "", "base_price": "0"})

    options = list(experience.options.all())
    assert len(options) == 3
    assert all(option.duration_minutes is None for option in options)
    assert all(option.group_value_id is None for option in options)


@pytest.mark.django_db
def test_formset_rejects_two_open_ended_rows():
    """Две строки «по договорённости» неразличимы для покупателя.

    Раньше формсет отбрасывал строки без количества как незаполненные, поэтому
    дубль доезжал до базы и падал там пятисоткой вместо ошибки в форме.
    """
    experience = make_experience()

    formset = build_formset(experience, [
        {"person_count": None, "price_gel": "300", "is_available": "on"},
        {"person_count": None, "price_gel": "400", "is_available": "on"},
    ])

    assert formset.is_valid() is False
    assert "по договорённости" in " ".join(formset.non_form_errors())


@pytest.mark.django_db
def test_formset_allows_open_ended_row_next_to_exact_ones():
    experience = make_experience()

    formset = build_formset(experience, [
        {"person_count": 2, "price_gel": "300", "is_available": "on"},
        {"person_count": None, "price_gel": "400", "is_available": "on"},
    ])

    assert formset.is_valid() is True, formset.errors or formset.non_form_errors()

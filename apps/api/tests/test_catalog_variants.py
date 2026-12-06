from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from catalog.models import (
    City,
    Experience,
    ExperienceOption,
    ExperienceOptionGroup,
    ExperienceOptionGroupValue,
    OptionGroupKind,
)


def make_experience(slug="ceramics"):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug,
        title=f"Experience {slug}",
        city=city,
        price_gel=Decimal("0"),
        is_active=True,
    )


def make_format_group(experience, values=("hand", "wheel")):
    group = ExperienceOptionGroup.objects.create(
        experience=experience,
        kind=OptionGroupKind.FORMAT,
        slug="format",
    )
    return group, [
        ExperienceOptionGroupValue.objects.create(
            group=group,
            slug=slug,
            title=slug,
            sort_order=index,
        )
        for index, slug in enumerate(values)
    ]


@pytest.mark.django_db
def test_multiple_rows_per_person_count_are_allowed():
    """Снятый unique_together больше не мешает нескольким комбинациям на одно кол-во."""
    experience = make_experience()

    ExperienceOption.objects.create(
        experience=experience, person_count=2, duration_minutes=120, price_gel=Decimal("320")
    )
    ExperienceOption.objects.create(
        experience=experience, person_count=2, duration_minutes=180, price_gel=Decimal("430")
    )

    assert experience.options.count() == 2


@pytest.mark.django_db
def test_duplicate_full_combination_is_rejected():
    experience = make_experience()
    _, values = make_format_group(experience)

    ExperienceOption.objects.create(
        experience=experience,
        person_count=2,
        duration_minutes=120,
        group_value=values[0],
        price_gel=Decimal("320"),
    )

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ExperienceOption.objects.create(
                experience=experience,
                person_count=2,
                duration_minutes=120,
                group_value=values[0],
                price_gel=Decimal("999"),
            )


@pytest.mark.django_db
def test_duplicate_people_only_rows_are_still_rejected():
    """Регрессия на снятый unique_together: без осей поведение не изменилось."""
    experience = make_experience()

    ExperienceOption.objects.create(
        experience=experience, person_count=2, price_gel=Decimal("320")
    )

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ExperienceOption.objects.create(
                experience=experience, person_count=2, price_gel=Decimal("400")
            )


@pytest.mark.django_db
def test_rows_with_and_without_axes_coexist():
    """(2, NULL, NULL) и (2, 120, NULL) — разные комбинации, а не дубль."""
    experience = make_experience()

    ExperienceOption.objects.create(
        experience=experience, person_count=2, price_gel=Decimal("320")
    )
    ExperienceOption.objects.create(
        experience=experience, person_count=2, duration_minutes=120, price_gel=Decimal("350")
    )

    assert experience.options.count() == 2


@pytest.mark.django_db
def test_duplicate_partial_combination_is_rejected_per_axis():
    """Каждое из четырёх частичных ограничений ловит свой сорт дубля."""
    experience = make_experience()
    _, values = make_format_group(experience)

    # (person, duration)
    ExperienceOption.objects.create(
        experience=experience, person_count=3, duration_minutes=120, price_gel=Decimal("390")
    )
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ExperienceOption.objects.create(
                experience=experience, person_count=3, duration_minutes=120, price_gel=Decimal("400")
            )

    # (person, group_value)
    ExperienceOption.objects.create(
        experience=experience, person_count=4, group_value=values[1], price_gel=Decimal("520")
    )
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ExperienceOption.objects.create(
                experience=experience, person_count=4, group_value=values[1], price_gel=Decimal("600")
            )


@pytest.mark.django_db
def test_full_clean_reports_duplicate_combination():
    """validate_constraints добирается до условных ограничений (не только БД)."""
    experience = make_experience()

    ExperienceOption.objects.create(
        experience=experience, person_count=2, duration_minutes=120, price_gel=Decimal("320")
    )
    duplicate = ExperienceOption(
        experience=experience, person_count=2, duration_minutes=120, price_gel=Decimal("999")
    )

    with pytest.raises(ValidationError):
        duplicate.full_clean()


@pytest.mark.django_db
def test_options_are_ordered_by_person_then_duration_with_nulls_first():
    """nulls_first фиксирует порядок: Postgres иначе кладёт NULL в конец."""
    experience = make_experience()

    ExperienceOption.objects.create(
        experience=experience, person_count=2, duration_minutes=180, price_gel=Decimal("430")
    )
    ExperienceOption.objects.create(
        experience=experience, person_count=2, duration_minutes=120, price_gel=Decimal("320")
    )
    ExperienceOption.objects.create(
        experience=experience, person_count=1, price_gel=Decimal("160")
    )

    assert [
        (option.person_count, option.duration_minutes)
        for option in experience.options.all()
    ] == [(1, None), (2, 120), (2, 180)]


@pytest.mark.django_db
def test_group_value_of_another_experience_is_rejected():
    experience = make_experience("ceramics")
    other = make_experience("pottery")
    _, other_values = make_format_group(other)

    option = ExperienceOption(
        experience=experience,
        person_count=2,
        group_value=other_values[0],
        price_gel=Decimal("320"),
    )

    with pytest.raises(ValidationError):
        option.full_clean()


@pytest.mark.django_db
def test_reserved_group_slug_is_rejected():
    """Слаг раздела становится именем query-параметра — занятые имена запрещены."""
    experience = make_experience()
    group = ExperienceOptionGroup(
        experience=experience,
        kind=OptionGroupKind.CUSTOM,
        slug="duration",
        title_ru="Вид",
        title_en="Kind",
        title_ka="სახე",
    )

    with pytest.raises(ValidationError):
        group.full_clean()


@pytest.mark.django_db
def test_custom_group_requires_title_in_all_locales():
    experience = make_experience()
    group = ExperienceOptionGroup(
        experience=experience,
        kind=OptionGroupKind.CUSTOM,
        slug="massage-kind",
        title_ru="Вид массажа",
        title_en="Massage type",
    )

    with pytest.raises(ValidationError):
        group.full_clean()


@pytest.mark.django_db
def test_format_group_does_not_require_title():
    """У пресетного раздела подпись берёт фронт из своих i18n-ключей."""
    experience = make_experience()
    group = ExperienceOptionGroup(
        experience=experience,
        kind=OptionGroupKind.FORMAT,
        slug="format",
    )

    group.full_clean()


@pytest.mark.django_db
def test_group_slug_is_unique_per_experience_only():
    """Один и тот же слаг у разных услуг — норма, у одной — дубль."""
    first = make_experience("ceramics")
    second = make_experience("pottery")

    ExperienceOptionGroup.objects.create(experience=first, slug="format")
    ExperienceOptionGroup.objects.create(experience=second, slug="format")

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ExperienceOptionGroup.objects.create(experience=first, slug="format")

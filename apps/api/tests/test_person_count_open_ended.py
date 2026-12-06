"""Количество человек: точное, «до N» и «по договорённости».

Групповым услугам точное число не подходит: семейная фотосессия рассчитана «до N
человек», а свадебная — на любое количество гостей. Второе выражено отсутствием
числа, а не отдельным значением: два представления одного состояния разъезжаются,
и на витрине это давало два неразличимых чипа «по договорённости».
"""

from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction

from catalog.models import City, Experience, ExperienceOption
from catalog.utils import experience_option_variant_snapshot


def _make_experience(slug: str) -> Experience:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug,
        title=f"Experience {slug}",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
        is_approved=True,
    )


def _add_option(
    experience: Experience,
    person_count=None,
    is_upper_bound: bool = False,
    price: str = "100.00",
    duration_minutes=None,
) -> ExperienceOption:
    return ExperienceOption.objects.create(
        experience=experience,
        person_count=person_count,
        person_count_is_upper_bound=is_upper_bound,
        duration_minutes=duration_minutes,
        price_gel=Decimal(price),
        is_available=True,
    )


def _slugs(response) -> set[str]:
    payload = response.json()
    items = payload["results"] if isinstance(payload, dict) and "results" in payload else payload
    return {item["slug"] for item in items}


@pytest.mark.django_db
def test_count_can_be_left_empty():
    """Пустое количество — это «по договорённости», а не незаполненная строка."""
    option = _add_option(_make_experience("any-count"))

    assert option.person_count is None
    assert option.person_count_is_upper_bound is False


@pytest.mark.django_db
def test_second_open_ended_row_is_rejected():
    """Иначе на витрине появлялись два неразличимых чипа «По договорённости»."""
    experience = _make_experience("two-open-ended")
    _add_option(experience)

    with pytest.raises(IntegrityError), transaction.atomic():
        _add_option(experience)


@pytest.mark.django_db
def test_open_ended_rows_may_differ_by_another_axis():
    """Разная продолжительность — разные комбинации, запрещать их незачем."""
    experience = _make_experience("open-ended-by-duration")
    _add_option(experience, duration_minutes=60)
    _add_option(experience, duration_minutes=120)

    assert experience.options.count() == 2


@pytest.mark.django_db
def test_upper_bound_is_exposed_in_the_api(client):
    experience = _make_experience("upper-bound-api")
    _add_option(experience, person_count=5, is_upper_bound=True)

    response = client.get(f"/api/catalog/experiences/{experience.slug}/")

    assert response.status_code == 200
    option = response.json()["options"][0]
    assert option["person_count"] == 5
    assert option["person_count_is_upper_bound"] is True


@pytest.mark.django_db
def test_open_ended_option_reports_no_count(client):
    experience = _make_experience("open-ended-api")
    _add_option(experience)

    response = client.get(f"/api/catalog/experiences/{experience.slug}/")

    assert response.status_code == 200
    assert response.json()["options"][0]["person_count"] is None


@pytest.mark.django_db
def test_snapshot_keeps_the_upper_bound_flag():
    """Иначе сертификат на «до 5 чел.» задним числом пообещает ровно пятерых."""
    option = _add_option(_make_experience("snapshot-bound"), person_count=5, is_upper_bound=True)

    snapshot = experience_option_variant_snapshot(option)

    assert snapshot["person_count"] == 5
    assert snapshot["person_count_is_upper_bound"] is True


@pytest.mark.django_db
def test_snapshot_of_open_ended_option_has_no_count():
    snapshot = experience_option_variant_snapshot(_add_option(_make_experience("snapshot-any")))

    assert snapshot["person_count"] is None
    assert snapshot["person_count_is_upper_bound"] is False


@pytest.mark.django_db
def test_legacy_option_without_the_flag_reads_as_exact():
    class _LegacyOption:
        person_count = 2
        duration_minutes = None
        price_gel = Decimal("100.00")
        group_value = None

    assert experience_option_variant_snapshot(_LegacyOption())["person_count_is_upper_bound"] is False


@pytest.mark.django_db
def test_upper_bound_matches_smaller_groups(client):
    """«До 5» подходит компании из трёх — иначе групповые услуги не найти."""
    _add_option(_make_experience("up-to-five"), person_count=5, is_upper_bound=True)
    _add_option(_make_experience("exactly-five"), person_count=5)

    slugs = _slugs(client.get("/api/catalog/experiences/?person_count=2"))

    assert "up-to-five" in slugs
    assert "exactly-five" not in slugs


@pytest.mark.django_db
def test_open_ended_option_matches_any_request(client):
    _add_option(_make_experience("wedding-any-size"))

    for requested in ("1", "2", "3"):
        response = client.get(f"/api/catalog/experiences/?person_count={requested}")

        assert response.status_code == 200
        assert "wedding-any-size" in _slugs(response), requested


@pytest.mark.django_db
def test_exact_option_still_matches_only_its_number(client):
    _add_option(_make_experience("exact-two"), person_count=2)

    assert "exact-two" in _slugs(client.get("/api/catalog/experiences/?person_count=2"))
    assert "exact-two" not in _slugs(client.get("/api/catalog/experiences/?person_count=1"))


@pytest.mark.django_db
def test_price_and_person_count_must_meet_on_one_option(client):
    """Регресс: условия обязаны выполняться одной комбинацией, а не разными."""
    experience = _make_experience("split-conditions")
    _add_option(experience, person_count=1, price="100.00")
    _add_option(experience, person_count=2, price="900.00")

    response = client.get("/api/catalog/experiences/?person_count=2&price_max=200")

    assert response.status_code == 200
    assert "split-conditions" not in _slugs(response)

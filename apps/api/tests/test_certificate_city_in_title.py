"""Город в названии услуги на сертификате — и он же держится в одну страницу.

Каталог называет услугу с городом, документ обязан называть её так же: иначе
одноимённые услуги в разных городах в сертификате неотличимы. Город приезжает
вместе с названием в снапшот, поэтому переезд партнёра не переписывает уже
выпущенный сертификат.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.template.loader import render_to_string
from django.utils import timezone

from catalog.models import (
    City,
    Experience,
    ExperienceOption,
    ExperienceOptionGroup,
    ExperienceOptionGroupValue,
)
from catalog.utils import experience_option_variant_snapshot, experience_title_i18n
from certificates.models import Certificate
from certificates.pdf import build_certificate_pdf_context


@pytest.fixture
def batumi(db):
    city, _ = City.objects.get_or_create(
        slug="batumi",
        defaults={"title": "Batumi"},
    )
    city.title_locative_ru = "в Батуми"
    city.title_locative_en = "in Batumi"
    city.title_locative_ka = "ბათუმში"
    city.save()
    return city


@pytest.mark.django_db
def test_snapshot_carries_the_city(batumi):
    experience = Experience.objects.create(
        slug="city-in-title",
        title="Свадебная фотосессия",
        title_ru="Свадебная фотосессия",
        title_en="Wedding photo session",
        title_ka="საქორწილო ფოტოსესია",
        city=batumi,
        price_gel=Decimal("450.00"),
    )

    snapshot = experience_title_i18n(experience)

    assert snapshot["ru"] == "Свадебная фотосессия в Батуми"
    assert snapshot["en"] == "Wedding photo session in Batumi"
    assert snapshot["ka"] == "საქორწილო ფოტოსესია ბათუმში"


@pytest.mark.django_db
def test_city_named_in_the_title_is_not_repeated(batumi):
    """Иначе выходит «Городская экскурсия по Батуми в Батуми»."""
    experience = Experience.objects.create(
        slug="city-already-named",
        title="Городская экскурсия по Батуми",
        title_ru="Городская экскурсия по Батуми",
        title_ka="ბათუმის ქალაქის ტური",
        city=batumi,
        price_gel=Decimal("120.00"),
    )

    snapshot = experience_title_i18n(experience)

    assert snapshot["ru"] == "Городская экскурсия по Батуми"
    assert snapshot["ka"] == "ბათუმის ქალაქის ტური"


@pytest.mark.django_db
def test_experience_without_a_city_form_keeps_its_title(batumi):
    """Незаполненная форма «где» — просто отсутствие приписки, не пустая строка."""
    batumi.title_locative_ru = ""
    batumi.title_locative_en = ""
    batumi.title_locative_ka = ""
    batumi.save()

    experience = Experience.objects.create(
        slug="city-without-form",
        title="Прогулка на катере",
        title_ru="Прогулка на катере",
        city=batumi,
        price_gel=Decimal("200.00"),
    )

    assert experience_title_i18n(experience)["ru"] == "Прогулка на катере"


def _worst_case_certificate(city) -> Certificate:
    """Всё, что растягивает документ: длинные тексты и полный набор строк деталей."""
    experience = Experience.objects.create(
        slug="pdf-worst-case",
        title=(
            "Свадебная фотосессия с профессиональным визажистом, стилистом "
            "и выездом на побережье"
        ),
        title_ru=(
            "Свадебная фотосессия с профессиональным визажистом, стилистом "
            "и выездом на побережье"
        ),
        title_ka=(
            "საქორწილო ფოტოსესია პროფესიონალ ვიზაჟისტთან, სტილისტთან "
            "და ზღვისპირზე გასვლით"
        ),
        short_description=(
            "Съёмка на набережной и в старом городе, обработка кадров, выезд "
            "на локацию, помощь стилиста в подборе образа и печать альбома"
        ),
        city=city,
        price_gel=Decimal("450.00"),
    )
    group = ExperienceOptionGroup.objects.create(
        experience=experience,
        kind="custom",
        slug="style",
        title="Стиль съёмки",
        title_ru="Стиль съёмки",
        title_ka="გადაღების სტილი",
    )
    value = ExperienceOptionGroupValue.objects.create(
        group=group,
        slug="classic",
        title="Классический с выездом",
        title_ru="Классический с выездом",
        title_ka="კლასიკური გასვლით",
    )
    option = ExperienceOption.objects.create(
        experience=experience,
        person_count=2,
        duration_minutes=150,
        price_gel=Decimal("450.00"),
        group_value=value,
    )

    return Certificate.objects.create(
        initial_amount_gel=Decimal("450.00"),
        # Остаток, не равный номиналу, добавляет ещё одну строку деталей.
        balance_gel=Decimal("120.00"),
        gifted_experience=experience,
        selected_experience=experience,
        selected_experience_option=option,
        gifted_experience_title_i18n=experience_title_i18n(experience),
        selected_experience_title_i18n=experience_title_i18n(experience),
        gifted_experience_person_count=2,
        selected_experience_person_count=2,
        gifted_experience_variant_snapshot=experience_option_variant_snapshot(option),
        selected_experience_variant_snapshot=experience_option_variant_snapshot(option),
        valid_from=timezone.now(),
        expires_at=timezone.now() + timedelta(days=365),
        recipient_name="Екатерина Александровна",
    )


def _page_count(certificate: Certificate, locale: str) -> int:
    """Число страниц спрашиваем у WeasyPrint: по сжатым байтам PDF его не сосчитать."""
    from weasyprint import HTML

    html = render_to_string(
        "certificates/pdf/certificate.html",
        {"ctx": build_certificate_pdf_context(certificate, locale)},
    )
    return len(HTML(string=html, base_url="http://localhost:3000").render().pages)


@pytest.mark.django_db
@pytest.mark.parametrize("message_length", [140, 220, 400])
def test_certificate_pdf_stays_on_one_page(batumi, message_length):
    """Перелив здесь — обрыв, а не деградация: у `.body` стоит page-break-inside: avoid,
    и вторая страница унесёт весь текст, оставив на первой одну фотографию.

    Длина поздравления выбрана по границам режимов плотности (0/1/2).
    """
    certificate = _worst_case_certificate(batumi)
    certificate.sender_message = (
        "Дорогая Катя, пусть этот день запомнится надолго и фотографии радуют годы. " * 10
    )[:message_length]
    certificate.save(update_fields=["sender_message"])

    for locale in ("ru", "en", "ka"):
        assert _page_count(certificate, locale) == 1, f"{locale}, {message_length} символов"


@pytest.mark.django_db
def test_pdf_names_the_city_in_the_experience_title(batumi):
    certificate = _worst_case_certificate(batumi)

    context = build_certificate_pdf_context(certificate, "ka")

    assert context.experience_title.endswith("ბათუმში")

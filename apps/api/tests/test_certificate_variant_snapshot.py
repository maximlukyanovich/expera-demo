"""Иммутабельность комбинации в выпущенном сертификате.

PROTECT на FK бережёт строку опции от удаления, но не её содержимое: партнёр
может переименовать формат, и без снапшота уже выпущенный сертификат задним
числом начал бы обещать другое.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import (
    City,
    Experience,
    ExperienceOption,
    ExperienceOptionGroup,
    ExperienceOptionGroupValue,
    OptionGroupKind,
    Partner,
)
from certificates.models import Certificate, CertificateActivation
from payments.models import Order, OrderStatus
from payments.services.certificates import create_certificate_for_paid_order


def _experience(slug="ceramics", *, with_partner=True):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    partner = Partner.objects.create(name="Demo Ceramics", email=f"{slug}@example.com") if with_partner else None
    return Experience.objects.create(
        slug=slug,
        title="Ceramics",
        city=city,
        price_gel=Decimal("0"),
        partner=partner,
        is_active=True,
        is_approved=True,
    )


def _variant(experience, *, person_count=2, duration=120, value_title="Гончарный круг", price="350.00"):
    group = ExperienceOptionGroup.objects.create(
        experience=experience,
        kind=OptionGroupKind.FORMAT,
        slug="format",
    )
    value = ExperienceOptionGroupValue.objects.create(
        group=group,
        slug="wheel",
        title=value_title,
        title_ru=value_title,
        title_en="Pottery wheel",
        title_ka="ჭურჭლის ბორბალი",
    )
    option = ExperienceOption.objects.create(
        experience=experience,
        person_count=person_count,
        duration_minutes=duration,
        group_value=value,
        price_gel=Decimal(price),
    )
    return group, value, option


def _paid_order(experience, option, *, amount="350.00"):
    return Order.objects.create(
        status=OrderStatus.PAID,
        amount_gel=Decimal(amount),
        experience=experience,
        experience_option=option,
        buyer_email="buyer@example.com",
        recipient_email="buyer@example.com",
        locale="ru",
        valid_from=timezone.now(),
    )


@pytest.mark.django_db
def test_paid_order_snapshots_the_full_variant():
    experience = _experience()
    _, _, option = _variant(experience)

    certificate = create_certificate_for_paid_order(order=_paid_order(experience, option))

    snapshot = certificate.selected_experience_variant_snapshot
    assert snapshot["person_count"] == 2
    assert snapshot["duration_minutes"] == 120
    assert snapshot["value"]["slug"] == "wheel"
    assert snapshot["value"]["title_i18n"]["ka"] == "ჭურჭლის ბორბალი"
    assert snapshot["group"]["kind"] == "format"
    # Подаренный снапшот на покупке совпадает с выбранным.
    assert certificate.gifted_experience_variant_snapshot == snapshot


@pytest.mark.django_db
def test_renaming_the_format_does_not_change_an_issued_certificate():
    experience = _experience()
    _, value, option = _variant(experience)
    certificate = create_certificate_for_paid_order(order=_paid_order(experience, option))

    value.title = "Лепка руками"
    value.title_ru = "Лепка руками"
    value.save(update_fields=["title", "title_ru"])

    certificate.refresh_from_db()
    assert certificate.selected_experience_variant_snapshot["value"]["title_i18n"]["ru"] == "Гончарный круг"
    # А живой объект действительно переименован — снапшот именно защищает, а не отстаёт случайно.
    assert certificate.selected_experience_option.group_value.title_ru == "Лепка руками"


@pytest.mark.django_db
def test_changing_the_option_price_does_not_change_the_snapshot():
    experience = _experience()
    _, _, option = _variant(experience)
    certificate = create_certificate_for_paid_order(order=_paid_order(experience, option))

    option.price_gel = Decimal("999.00")
    option.save(update_fields=["price_gel"])

    certificate.refresh_from_db()
    assert certificate.selected_experience_variant_snapshot["price_gel"] == "350.00"


@pytest.mark.django_db
def test_snapshot_is_empty_without_a_selected_option():
    experience = _experience()
    order = _paid_order(experience, None, amount="100.00")

    certificate = create_certificate_for_paid_order(order=order)

    assert certificate.selected_experience_variant_snapshot == {}


@pytest.mark.django_db
def test_purchase_stub_snapshots_the_variant(client):
    experience = _experience("stub-ceramics")
    _, _, option = _variant(experience)

    response = client.post(
        "/api/certificates/purchase/",
        data={
            "experience_slug": "stub-ceramics",
            "experience_option_id": str(option.id),
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
            "locale": "ru",
        },
        content_type="application/json",
    )

    assert response.status_code == 201
    certificate = Certificate.objects.get(public_id=response.json()["public_id"])
    assert certificate.gifted_experience_variant_snapshot["duration_minutes"] == 120
    assert certificate.selected_experience_variant_snapshot["value"]["slug"] == "wheel"


@pytest.mark.django_db
def test_select_experience_rewrites_the_snapshot_when_voucher_mode_off(client, settings):
    settings.CERTIFICATE_VOUCHER_MODE = False
    gifted = _experience("gifted-exp")
    _, _, gifted_option = _variant(gifted, price="200.00")
    certificate = create_certificate_for_paid_order(
        order=_paid_order(gifted, gifted_option, amount="500.00")
    )

    other = _experience("other-exp")
    _, _, other_option = _variant(other, person_count=1, duration=180, value_title="Лепка руками", price="180.00")

    response = client.post(
        f"/api/certificates/{certificate.public_id}/select-experience/",
        data={"experience_slug": "other-exp", "experience_option_id": str(other_option.id)},
        content_type="application/json",
    )

    assert response.status_code == 200
    certificate.refresh_from_db()
    assert certificate.selected_experience_variant_snapshot["duration_minutes"] == 180
    assert certificate.selected_experience_variant_snapshot["value"]["title_i18n"]["ru"] == "Лепка руками"
    # Подаренный снапшот — запись о подарке, он не переписывается.
    assert certificate.gifted_experience_variant_snapshot["duration_minutes"] == 120


@pytest.mark.django_db
def test_select_experience_leaves_the_snapshot_alone_in_voucher_mode(client, settings):
    settings.CERTIFICATE_VOUCHER_MODE = True
    gifted = _experience("voucher-gifted")
    _, _, gifted_option = _variant(gifted, price="200.00")
    certificate = create_certificate_for_paid_order(
        order=_paid_order(gifted, gifted_option, amount="500.00")
    )

    other = _experience("voucher-other")
    _, _, other_option = _variant(other, person_count=1, duration=180, price="180.00")

    response = client.post(
        f"/api/certificates/{certificate.public_id}/select-experience/",
        data={"experience_slug": "voucher-other", "experience_option_id": str(other_option.id)},
        content_type="application/json",
    )

    assert response.status_code == 403
    certificate.refresh_from_db()
    assert certificate.selected_experience_variant_snapshot["duration_minutes"] == 120


@pytest.mark.django_db
def test_certificate_api_exposes_the_variant_snapshot(client):
    experience = _experience("api-variant")
    _, _, option = _variant(experience)
    certificate = create_certificate_for_paid_order(order=_paid_order(experience, option))

    body = client.get(f"/api/certificates/{certificate.public_id}/").json()

    assert body["selected_experience_variant_snapshot"]["duration_minutes"] == 120
    assert body["selected_experience_option"]["duration_minutes"] == 120
    assert body["selected_experience_option"]["group_value_title_i18n"]["en"] == "Pottery wheel"


@pytest.mark.django_db
def test_pdf_context_renders_the_variant_from_the_snapshot():
    from certificates.pdf import build_certificate_pdf_context

    experience = _experience("pdf-variant")
    _, value, option = _variant(experience)
    certificate = create_certificate_for_paid_order(order=_paid_order(experience, option))

    value.title_ru = "Переименовано"
    value.save(update_fields=["title_ru"])

    context = build_certificate_pdf_context(certificate, "ru")

    assert context.show_duration is True
    assert context.duration_value == "2 ч"
    assert context.variant_group_label == "Формат"
    assert context.variant_group_value == "Гончарный круг"


@pytest.mark.django_db
def test_pdf_context_hides_the_variant_rows_without_axes():
    from certificates.pdf import build_certificate_pdf_context

    experience = _experience("pdf-plain")
    option = ExperienceOption.objects.create(
        experience=experience, person_count=1, price_gel=Decimal("100.00")
    )
    certificate = create_certificate_for_paid_order(
        order=_paid_order(experience, option, amount="100.00")
    )

    context = build_certificate_pdf_context(certificate, "ru")

    assert context.show_duration is False
    assert context.show_variant_group is False


@pytest.mark.django_db
def test_invoice_describes_the_purchased_variant():
    from certificates.invoice import build_invoice_pdf_context

    experience = _experience("invoice-variant")
    _, _, option = _variant(experience)
    certificate = create_certificate_for_paid_order(order=_paid_order(experience, option))

    context = build_invoice_pdf_context(certificate, "ru")

    assert context.variant_suffix == "2 ч · Гончарный круг"
    assert context.people_count_suffix == "на 2 чел."


@pytest.mark.django_db
def test_legacy_certificate_without_snapshot_falls_back_to_the_live_option():
    from certificates.pdf import build_certificate_pdf_context

    experience = _experience("legacy-variant")
    _, _, option = _variant(experience)
    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("350.00"),
        balance_gel=Decimal("350.00"),
        expires_at=timezone.now() + timedelta(days=365),
        gifted_experience=experience,
        selected_experience=experience,
        selected_experience_option=option,
    )

    context = build_certificate_pdf_context(certificate, "ru")

    assert context.duration_value == "2 ч"
    assert context.variant_group_value == "Гончарный круг"


@pytest.mark.django_db
def test_activation_snapshots_the_variant(client):
    """Активация фиксирует комбинацию так же, как фиксирует цену."""
    experience = _experience("activation-variant")
    _, _, option = _variant(experience)
    certificate = create_certificate_for_paid_order(order=_paid_order(experience, option))

    response = client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )

    assert response.status_code == 201
    activation = CertificateActivation.objects.get(certificate=certificate)
    assert activation.variant_snapshot["duration_minutes"] == 120
    assert activation.variant_snapshot["value"]["title_i18n"]["ru"] == "Гончарный круг"


@pytest.mark.django_db
def test_partner_sees_the_sold_variant_after_a_rename(client):
    """Партнёр обязан оказать проданное, а не текущее содержимое каталога.

    До снапшота на активации партнёрский экран читал живой FK: партнёр
    переименовывал формат и видел новое название, а получатель приходил за тем,
    что купил.
    """
    experience = _experience("partner-variant")
    _, value, option = _variant(experience)
    certificate = create_certificate_for_paid_order(order=_paid_order(experience, option))
    client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )
    activation = CertificateActivation.objects.get(certificate=certificate)

    value.title = "Тайский"
    value.title_ru = "Тайский"
    value.save(update_fields=["title", "title_ru"])

    response = client.post(
        "/api/partner/redemptions/lookup/",
        data={"redemption_code": activation.redemption_code},
        content_type="application/json",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["variant_snapshot"]["value"]["title_i18n"]["ru"] == "Гончарный круг"
    assert body["variant_snapshot"]["duration_minutes"] == 120

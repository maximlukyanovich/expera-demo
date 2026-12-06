from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience, Partner
from catalog.utils import get_partner_snapshot
from payments.models import Order, OrderStatus
from payments.services.certificates import create_certificate_for_paid_order


def _experience(*, partner=None, slug="snap-exp"):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug,
        title="Spa day",
        city=city,
        price_gel=Decimal("150.00"),
        is_active=True,
        is_approved=True,
        partner=partner,
    )


def _order(experience):
    return Order.objects.create(
        status=OrderStatus.PAID,
        amount_gel=experience.price_gel,
        experience=experience,
        buyer_email="buyer@example.com",
        recipient_email="recipient@example.com",
        recipient_name="Аня",
        locale="ru",
        valid_from=timezone.now() - timedelta(minutes=1),
    )


@pytest.mark.django_db
def test_certificate_snapshots_partner_at_purchase():
    partner = Partner.objects.create(
        name="Acme Spa", email="p@example.com", legal_name="ИП Иванов И. И.",
        tax_id="304987654",
    )
    exp = _experience(partner=partner)
    order = _order(exp)

    certificate = create_certificate_for_paid_order(order=order)

    assert certificate.partner_name == "Acme Spa"
    assert certificate.partner_legal_name == "ИП Иванов И. И."
    assert certificate.partner_tax_id == "304987654"


@pytest.mark.django_db
def test_partner_legal_name_falls_back_to_name():
    partner = Partner.objects.create(name="Acme Spa", email="p@example.com")  # legal_name пуст
    exp = _experience(partner=partner, slug="snap-exp-fallback")
    order = _order(exp)

    certificate = create_certificate_for_paid_order(order=order)

    assert certificate.partner_name == "Acme Spa"
    assert certificate.partner_legal_name == "Acme Spa"


@pytest.mark.django_db
def test_snapshot_is_immutable_after_partner_rename():
    partner = Partner.objects.create(name="Acme Spa", email="p@example.com")
    exp = _experience(partner=partner, slug="snap-exp-immutable")
    order = _order(exp)

    certificate = create_certificate_for_paid_order(order=order)

    # Переименование партнёра не меняет снапшот на сертификате.
    partner.name = "Renamed Spa"
    partner.legal_name = "ООО Ренейм"
    partner.save()
    certificate.refresh_from_db()

    assert certificate.partner_name == "Acme Spa"
    assert certificate.partner_legal_name == "Acme Spa"


@pytest.mark.django_db
def test_get_partner_snapshot_partnerless():
    exp = _experience(partner=None, slug="snap-exp-partnerless")
    snapshot = get_partner_snapshot(exp)
    assert snapshot == {"partner_name": "", "partner_legal_name": "", "partner_tax_id": ""}


@pytest.mark.django_db
def test_partner_legal_display_name_property():
    with_legal = Partner.objects.create(
        name="Acme Spa", email="p1@example.com", legal_name="ИП Иванов"
    )
    without_legal = Partner.objects.create(name="Beta Spa", email="p2@example.com")

    assert with_legal.legal_display_name == "ИП Иванов"
    assert without_legal.legal_display_name == "Beta Spa"

"""Тесты инварианта «цена услуги фиксируется в момент выбора» (Трек A).

Модель — experience-voucher: цена подаренной/выбранной услуги фиксируется снапшотом
и не зависит от последующего изменения цены партнёром. Инвариант флаго-независим
(держится и при CERTIFICATE_VOUCHER_MODE ON, и при OFF).
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience, ExperienceOption, Partner
from certificates.models import Certificate, CertificateActivation


def _city():
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return city


def _partner(email="price-partner@example.com"):
    return Partner.objects.create(name="Price Partner", email=email)


def _experience(slug, *, price="150.00", partner=None):
    return Experience.objects.create(
        slug=slug,
        title="Price Experience",
        city=_city(),
        price_gel=Decimal(price),
        is_active=True,
        is_approved=True,
        partner=partner,
    )


def _cert(experience, *, balance="150.00", selected_price=None, gifted_price=None):
    return Certificate.objects.create(
        initial_amount_gel=Decimal(balance),
        balance_gel=Decimal(balance),
        expires_at=timezone.now() + timedelta(days=365),
        gifted_experience=experience,
        selected_experience=experience,
        gifted_experience_price_gel=Decimal(gifted_price) if gifted_price else None,
        selected_experience_price_gel=Decimal(selected_price) if selected_price else None,
    )


def _activate(client, certificate):
    return client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )


def _select(client, certificate, slug, option_id=None):
    data = {"experience_slug": slug}
    if option_id is not None:
        data["experience_option_id"] = str(option_id)
    return client.post(
        f"/api/certificates/{certificate.public_id}/select-experience/",
        data=data,
        content_type="application/json",
    )


# --- (1) партнёр поднял цену → подаренная услуга не блокируется --------------------------


@pytest.mark.django_db
def test_partner_price_increase_does_not_block_gifted_service(client, settings):
    settings.CERTIFICATE_VOUCHER_MODE = False
    # Партнёр поднял live-цену до 999, но при покупке было зафиксировано 150.
    exp = _experience("rise", price="999.00")
    cert = _cert(exp, balance="150.00", selected_price="150.00")

    resp = _activate(client, cert)

    assert resp.status_code == 201
    activation = CertificateActivation.objects.get(id=resp.json()["id"])
    assert activation.locked_price_gel == Decimal("150.00")  # снапшот, не live 999


# --- (2) партнёр понизил цену → используется снапшот -------------------------------------


@pytest.mark.django_db
def test_partner_price_decrease_uses_snapshot(client, settings):
    settings.CERTIFICATE_VOUCHER_MODE = False
    exp = _experience("drop", price="50.00")  # live упала
    cert = _cert(exp, balance="150.00", selected_price="150.00")

    resp = _activate(client, cert)

    assert resp.status_code == 201
    activation = CertificateActivation.objects.get(id=resp.json()["id"])
    assert activation.locked_price_gel == Decimal("150.00")  # снапшот, не live 50


# --- (3) voucher ON и OFF дают одинаковый locked_price для подаренной услуги -------------


@pytest.mark.django_db
def test_locked_price_identical_voucher_on_and_off(client, settings):
    exp_on = _experience("par-on", price="999.00", partner=_partner())
    cert_on = _cert(exp_on, balance="150.00", selected_price="150.00", gifted_price="150.00")
    settings.CERTIFICATE_VOUCHER_MODE = True
    resp_on = _activate(client, cert_on)
    assert resp_on.status_code == 201
    locked_on = CertificateActivation.objects.get(id=resp_on.json()["id"]).locked_price_gel

    exp_off = _experience("par-off", price="999.00")
    cert_off = _cert(exp_off, balance="150.00", selected_price="150.00", gifted_price="150.00")
    settings.CERTIFICATE_VOUCHER_MODE = False
    resp_off = _activate(client, cert_off)
    assert resp_off.status_code == 201
    locked_off = CertificateActivation.objects.get(id=resp_off.json()["id"]).locked_price_gel

    assert locked_on == locked_off == Decimal("150.00")


# --- (4) legacy-сертификат без снапшота → fallback на номинал ----------------------------


@pytest.mark.django_db
def test_legacy_certificate_without_snapshot_falls_back(client, settings):
    """Legacy без снапшота: fallback сохраняет прежнее поведение (voucher → номинал)."""
    settings.CERTIFICATE_VOUCHER_MODE = True
    exp = _experience("legacy", price="999.00", partner=_partner())
    # Снапшот не задан (как у сертификатов до миграции).
    cert = _cert(exp, balance="150.00", selected_price=None, gifted_price=None)
    assert cert.selected_experience_price_gel is None

    resp = _activate(client, cert)

    assert resp.status_code == 201
    activation = CertificateActivation.objects.get(id=resp.json()["id"])
    assert activation.locked_price_gel == Decimal("150.00")  # fallback = номинал (voucher)


# --- (5) опции: снапшот берётся из option-цены при выборе --------------------------------


@pytest.mark.django_db
def test_option_price_is_snapshotted_on_selection(client, settings):
    settings.CERTIFICATE_VOUCHER_MODE = False
    original = _experience("opt-original", price="100.00")
    target = _experience("opt-target", price="90.00")
    option = ExperienceOption.objects.create(
        experience=target, price_gel=Decimal("130.00"), person_count=2, is_available=True
    )
    cert = _cert(original, balance="150.00", selected_price="100.00")

    resp = _select(client, cert, "opt-target", option_id=option.id)

    assert resp.status_code == 200
    cert.refresh_from_db()
    assert cert.selected_experience_price_gel == Decimal("130.00")  # option-цена, не base 90


# --- (6) multi-use: снапшот обнуляется после активации ----------------------------------


@pytest.mark.django_db
def test_snapshot_cleared_after_activation(client, settings):
    settings.CERTIFICATE_VOUCHER_MODE = False
    exp = _experience("reuse", price="150.00")
    cert = _cert(exp, balance="150.00", selected_price="150.00")

    resp = _activate(client, cert)
    assert resp.status_code == 201

    cert.refresh_from_db()
    assert cert.selected_experience_price_gel is None
    assert cert.selected_experience_id is None


# --- (7) перевыбор ре-фиксирует цену на момент нового выбора -----------------------------


@pytest.mark.django_db
def test_reselection_refixes_price_at_selection_moment(client, settings):
    settings.CERTIFICATE_VOUCHER_MODE = False
    a = _experience("re-a", price="100.00")
    b = _experience("re-b", price="120.00")
    cert = _cert(a, balance="150.00", selected_price="100.00")

    # Перевыбор на B → цена фиксируется на 120.
    resp = _select(client, cert, "re-b")
    assert resp.status_code == 200
    cert.refresh_from_db()
    assert cert.selected_experience_price_gel == Decimal("120.00")

    # Партнёр поднял цену B после выбора — активация игнорирует live.
    b.price_gel = Decimal("999.00")
    b.save(update_fields=["price_gel"])

    resp = _activate(client, cert)
    assert resp.status_code == 201
    activation = CertificateActivation.objects.get(id=resp.json()["id"])
    assert activation.locked_price_gel == Decimal("120.00")


# --- (8) over-budget выбор отбивается на select-endpoint ---------------------------------


@pytest.mark.django_db
def test_over_budget_selection_rejected(client, settings):
    settings.CERTIFICATE_VOUCHER_MODE = False
    original = _experience("ob-original", price="150.00")
    _experience("ob-expensive", price="500.00")
    cert = _cert(original, balance="150.00", selected_price="150.00")

    resp = _select(client, cert, "ob-expensive")

    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "selected_experience_over_balance"
    cert.refresh_from_db()
    assert cert.selected_experience_id == original.id  # выбор не изменился


# --- (9) покупка проставляет снапшот цены ------------------------------------------------


@pytest.mark.django_db
def test_paid_order_populates_price_snapshot():
    from payments.models import Order, OrderStatus
    from payments.services.certificates import create_certificate_for_paid_order

    exp = _experience("paid", price="150.00", partner=_partner())
    order = Order.objects.create(
        status=OrderStatus.PAID,
        amount_gel=Decimal("150.00"),
        experience=exp,
        buyer_email="buyer@example.com",
        recipient_email="recipient@example.com",
        locale="ru",
        valid_from=timezone.now() - timedelta(minutes=1),
    )

    cert = create_certificate_for_paid_order(order=order)

    assert cert.gifted_experience_price_gel == Decimal("150.00")
    assert cert.selected_experience_price_gel == Decimal("150.00")


@pytest.mark.django_db
def test_certificate_api_exposes_price_snapshot(client):
    """Клиент показывает цену активации, поэтому снапшот обязан быть в API.

    Иначе фронт вынужден брать live-цену каталога, и при росте цены партнёром
    сводка перед активацией покажет не то, что спишется.
    """
    exp = _experience("api-snapshot-exp", price="150.00")
    cert = _cert(exp, selected_price="150.00")

    # Партнёр поднял цену уже после фиксации.
    exp.price_gel = Decimal("200.00")
    exp.save(update_fields=["price_gel"])

    response = client.get(f"/api/certificates/{cert.public_id}/")

    assert response.status_code == 200
    body = response.json()
    assert body["selected_experience_price_gel"] == "150.00"
    assert body["selected_experience"]["price_gel"] == "200.00"


@pytest.mark.django_db
def test_certificate_api_price_snapshot_null_for_legacy(client):
    exp = _experience("api-legacy-exp", price="150.00")
    cert = _cert(exp, selected_price=None)

    response = client.get(f"/api/certificates/{cert.public_id}/")

    assert response.json()["selected_experience_price_gel"] is None


# --- (7) акция применяется при выборе услуги ---------------------------------------------


@pytest.mark.django_db
def test_select_experience_applies_promo_factor(client, settings):
    """Выбор услуги во время акции фиксирует дисконтированную цену.

    Раньше здесь бралась сырая цена комбинации, и получатель фиксировал
    недисконтированную сумму — она же уходит в locked_price_gel при активации.
    """
    settings.CERTIFICATE_VOUCHER_MODE = False
    exp = _experience("promo-select", price="200.00")
    exp.discount_percent = 25
    exp.promo_valid_until = timezone.now() + timedelta(days=7)
    exp.save(update_fields=["discount_percent", "promo_valid_until"])
    option = ExperienceOption.objects.create(
        experience=exp, person_count=1, price_gel=Decimal("200.00")
    )
    cert = _cert(exp, balance="300.00", selected_price="300.00")

    response = _select(client, cert, "promo-select", option_id=option.id)

    assert response.status_code == 200
    cert.refresh_from_db()
    assert cert.selected_experience_price_gel == Decimal("150.00")


@pytest.mark.django_db
def test_select_experience_without_promo_keeps_option_price(client, settings):
    settings.CERTIFICATE_VOUCHER_MODE = False
    exp = _experience("plain-select", price="200.00")
    option = ExperienceOption.objects.create(
        experience=exp, person_count=1, price_gel=Decimal("200.00")
    )
    cert = _cert(exp, balance="300.00", selected_price="300.00")

    _select(client, cert, "plain-select", option_id=option.id)

    cert.refresh_from_db()
    assert cert.selected_experience_price_gel == Decimal("200.00")

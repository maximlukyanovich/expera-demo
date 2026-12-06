"""Тесты обратимого фича-флага CERTIFICATE_VOUCHER_MODE (Фаза 1).

Инварианты voucher-mode проверяются в обоих режимах флага (см. docs/business/VOUCHER_MODE_SPEC.md §6):
при ON — ваучер на одну услугу+партнёра по уплаченному номиналу (без смены услуги, остатка и
повторных активаций); при OFF — старая multi-use/wallet-модель работает без изменений (регресс).
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience, Partner
from certificates.models import (
    Certificate,
    CertificateActivation,
    CertificateActivationStatus,
    NoShowReason,
)


def _city():
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return city


def _partner(name="Voucher Partner", email="voucher-partner@example.com"):
    return Partner.objects.create(name=name, email=email)


def _experience(slug="voucher-exp", *, partner=None, price="150.00", **extra):
    return Experience.objects.create(
        slug=slug,
        title="Voucher Experience",
        city=_city(),
        price_gel=Decimal(price),
        is_active=True,
        is_approved=True,
        partner=partner,
        **extra,
    )


def _purchase_payload(slug):
    return {
        "experience_slug": slug,
        "buyer_email": "buyer@example.com",
        "recipient_same_as_buyer": True,
        "locale": "ru",
    }


def _payments_start_payload(slug):
    return {
        "experience_slug": slug,
        "buyer_email": "buyer@example.com",
        "recipient_same_as_buyer": True,
        "locale": "ru",
        "valid_from": timezone.now().isoformat(),
        "payment_method": "card",
    }


def _certificate(experience, *, balance="150.00"):
    return Certificate.objects.create(
        initial_amount_gel=Decimal(balance),
        balance_gel=Decimal(balance),
        expires_at=timezone.now() + timedelta(days=365),
        gifted_experience=experience,
        selected_experience=experience,
    )


# --- C1: фиксация услуги/партнёра/цены при покупке -----------------------------------------


@pytest.mark.django_db
def test_purchase_rejects_partnerless_experience_when_voucher_mode(client, settings):
    """Stub-покупка услуги без партнёра при ON отклоняется, сертификат не создаётся."""
    settings.CERTIFICATE_VOUCHER_MODE = True
    _experience(slug="no-partner", partner=None)

    response = client.post(
        "/api/certificates/purchase/",
        data=_purchase_payload("no-partner"),
        content_type="application/json",
    )

    assert response.status_code == 400
    assert Certificate.objects.count() == 0


@pytest.mark.django_db
def test_purchase_allows_partnerless_experience_when_flag_off(client, settings):
    """Регресс: при OFF услуга без партнёра покупается как раньше."""
    settings.CERTIFICATE_VOUCHER_MODE = False
    _experience(slug="no-partner-off", partner=None)

    response = client.post(
        "/api/certificates/purchase/",
        data=_purchase_payload("no-partner-off"),
        content_type="application/json",
    )

    assert response.status_code == 201
    assert Certificate.objects.count() == 1


@pytest.mark.django_db
def test_purchase_fixes_service_and_partner_when_voucher_mode(client, settings):
    """При ON услуга с партнёром покупается; selected == gifted, партнёр зафиксирован, цена = номинал."""
    settings.CERTIFICATE_VOUCHER_MODE = True
    partner = _partner()
    _experience(slug="with-partner", partner=partner, price="150.00")

    response = client.post(
        "/api/certificates/purchase/",
        data=_purchase_payload("with-partner"),
        content_type="application/json",
    )

    assert response.status_code == 201
    certificate = Certificate.objects.get(public_id=response.json()["public_id"])
    assert certificate.selected_experience_id == certificate.gifted_experience_id
    assert certificate.gifted_experience.partner_id == partner.id
    assert certificate.balance_gel == Decimal("150.00")
    assert certificate.initial_amount_gel == Decimal("150.00")


@pytest.mark.django_db
def test_payments_start_rejects_partnerless_experience_when_voucher_mode(client, settings):
    """Боевой путь оплаты: при ON услуга без партнёра отклоняется с voucher_mode_partner_required."""
    settings.CERTIFICATE_VOUCHER_MODE = True
    _experience(slug="pay-no-partner", partner=None)

    response = client.post(
        "/api/payments/start/",
        data=_payments_start_payload("pay-no-partner"),
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "voucher_mode_partner_required"
    assert Certificate.objects.count() == 0


@pytest.mark.django_db
def test_payments_start_allows_experience_with_partner_when_voucher_mode(client, settings):
    """При ON услуга с партнёром проходит оплату (stub) и создаёт ваучер."""
    settings.CERTIFICATE_VOUCHER_MODE = True
    _experience(slug="pay-with-partner", partner=_partner(), price="200.00")

    response = client.post(
        "/api/payments/start/",
        data=_payments_start_payload("pay-with-partner"),
        content_type="application/json",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "succeeded"
    certificate = Certificate.objects.get(public_id=body["certificate_public_id"])
    assert certificate.balance_gel == Decimal("200.00")
    assert certificate.selected_experience_id == certificate.gifted_experience_id


# --- C2: блок смены услуги (select-experience) --------------------------------------------


@pytest.mark.django_db
def test_select_experience_blocked_when_voucher_mode(client, settings):
    """При ON смена услуги отклоняется 403 voucher_mode_experience_locked; выбор не меняется."""
    settings.CERTIFICATE_VOUCHER_MODE = True
    original = _experience(slug="voucher-original", partner=_partner())
    _experience(slug="voucher-other", partner=_partner(email="other@example.com"))
    certificate = _certificate(original)

    response = client.post(
        f"/api/certificates/{certificate.public_id}/select-experience/",
        data={"experience_slug": "voucher-other"},
        content_type="application/json",
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "voucher_mode_experience_locked"
    certificate.refresh_from_db()
    assert certificate.selected_experience_id == original.id


@pytest.mark.django_db
def test_select_experience_works_when_flag_off(client, settings):
    """Регресс: при OFF смена услуги работает как раньше."""
    settings.CERTIFICATE_VOUCHER_MODE = False
    original = _experience(slug="off-original")
    other = _experience(slug="off-other")
    certificate = _certificate(original)

    response = client.post(
        f"/api/certificates/{certificate.public_id}/select-experience/",
        data={"experience_slug": "off-other"},
        content_type="application/json",
    )

    assert response.status_code == 200
    certificate.refresh_from_db()
    assert certificate.selected_experience_id == other.id


# --- C3: single-use активация + остаток=0 + locked=номинал ---------------------------------


@pytest.mark.django_db
def test_voucher_activation_locks_paid_nominal_and_zeroes_balance(client, settings):
    """При ON цена активации = уплаченный номинал (не live-цена); после redeemed остаток = 0."""
    settings.CERTIFICATE_VOUCHER_MODE = True
    # Партнёр поднял цену услуги после продажи (live=999), но ваучер оплачен на 150.
    exp = _experience(slug="voucher-redeem", partner=_partner(), price="999.00")
    certificate = _certificate(exp, balance="150.00")

    resp = client.post(
        f"/api/certificates/{certificate.public_id}/activate/", content_type="application/json"
    )
    assert resp.status_code == 201
    activation = CertificateActivation.objects.get(id=resp.json()["id"])
    assert activation.locked_price_gel == Decimal("150.00")
    assert activation.locked_price_gel == certificate.balance_gel == certificate.initial_amount_gel

    activation.mark_redeemed()

    certificate.refresh_from_db()
    assert certificate.balance_gel == Decimal("0.00")
    assert certificate.gifted_experience_was_replaced is False


@pytest.mark.django_db
def test_voucher_no_show_zeroes_balance(client, settings):
    """При ON после no_show остаток тоже обнуляется."""
    settings.CERTIFICATE_VOUCHER_MODE = True
    exp = _experience(slug="voucher-noshow", partner=_partner())
    certificate = _certificate(exp, balance="150.00")
    reason = NoShowReason.objects.create(code="client-absent", is_active=True)

    resp = client.post(
        f"/api/certificates/{certificate.public_id}/activate/", content_type="application/json"
    )
    activation = CertificateActivation.objects.get(id=resp.json()["id"])
    activation.mark_booking_confirmed()
    activation.mark_no_show(reason=reason)

    certificate.refresh_from_db()
    assert certificate.balance_gel == Decimal("0.00")


@pytest.mark.django_db
def test_voucher_second_activation_blocked_after_redeem(client, settings):
    """При ON повторная активация после погашения отклоняется voucher_mode_already_used."""
    settings.CERTIFICATE_VOUCHER_MODE = True
    exp = _experience(slug="voucher-single", partner=_partner())
    certificate = _certificate(exp, balance="150.00")

    resp = client.post(
        f"/api/certificates/{certificate.public_id}/activate/", content_type="application/json"
    )
    activation = CertificateActivation.objects.get(id=resp.json()["id"])
    activation.mark_redeemed()

    resp2 = client.post(
        f"/api/certificates/{certificate.public_id}/activate/", content_type="application/json"
    )
    assert resp2.status_code == 400
    assert resp2.json()["error"]["code"] == "voucher_mode_already_used"
    assert certificate.activations.count() == 1


@pytest.mark.django_db
def test_off_mode_partial_consumption_and_multiuse(client, settings):
    """Регресс: legacy-сертификат без снапшота при OFF → fallback на live-цену, остаток
    списывается частично, услуга сбрасывается (multi-use)."""
    settings.CERTIFICATE_VOUCHER_MODE = False
    exp = _experience(slug="off-multiuse", price="120.00")
    certificate = _certificate(exp, balance="250.00")

    resp = client.post(
        f"/api/certificates/{certificate.public_id}/activate/", content_type="application/json"
    )
    activation = CertificateActivation.objects.get(id=resp.json()["id"])
    assert activation.locked_price_gel == Decimal("120.00")

    activation.mark_redeemed()

    certificate.refresh_from_db()
    assert certificate.balance_gel == Decimal("130.00")
    assert certificate.selected_experience_id is None


# --- C4: признак voucher_mode в сериализаторе ----------------------------------------------


@pytest.mark.django_db
def test_serializer_exposes_voucher_mode_true(client, settings):
    """При ON ответ сертификата содержит voucher_mode == true."""
    settings.CERTIFICATE_VOUCHER_MODE = True
    certificate = _certificate(_experience(slug="voucher-serialize", partner=_partner()))

    resp = client.get(f"/api/certificates/{certificate.public_id}/")

    assert resp.status_code == 200
    assert resp.json()["voucher_mode"] is True


@pytest.mark.django_db
def test_serializer_exposes_voucher_mode_false(client, settings):
    """При OFF ответ сертификата содержит voucher_mode == false."""
    settings.CERTIFICATE_VOUCHER_MODE = False
    certificate = _certificate(_experience(slug="wallet-serialize"))

    resp = client.get(f"/api/certificates/{certificate.public_id}/")

    assert resp.status_code == 200
    assert resp.json()["voucher_mode"] is False

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience
from certificates.models import Certificate, CertificateActivation, CertificateActivationStatus, NoShowReason


@pytest.mark.django_db
def test_partner_lookup_returns_tokenized_url(client, settings):
    settings.PARTNER_PORTAL_BASE_URL = "http://localhost:3000/ru"

    city, _ = City.objects.get_or_create(slug="batumi", defaults={"title": "Batumi"})
    experience = Experience.objects.create(
        slug="jetski",
        title="Jet Ski",
        city=city,
        price_gel=Decimal("200.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("300.00"),
        balance_gel=Decimal("300.00"),
        expires_at=timezone.now() + timedelta(days=365),
        selected_experience=experience,
    )

    activate_resp = client.post(f"/api/certificates/{certificate.public_id}/activate/", content_type="application/json")
    assert activate_resp.status_code == 201

    redemption_code = activate_resp.json()["redemption_code"]

    lookup_resp = client.post(
        "/api/partner/redemptions/lookup/",
        data={"redemption_code": redemption_code},
        content_type="application/json",
    )
    assert lookup_resp.status_code == 200

    payload = lookup_resp.json()
    assert payload["status"] == "activated"
    assert payload["tokenized_url"].startswith("http://localhost:3000/ru/partner/activation/")
    assert payload["allowed_actions"] == ["confirm_booking", "decline_booking"]


@pytest.mark.django_db
def test_partner_confirm_and_redeem_consumes_balance_once(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="quad",
        title="Quad",
        city=city,
        price_gel=Decimal("120.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("300.00"),
        balance_gel=Decimal("300.00"),
        expires_at=timezone.now() + timedelta(days=365),
        selected_experience=experience,
    )

    activate_resp = client.post(f"/api/certificates/{certificate.public_id}/activate/", content_type="application/json")
    assert activate_resp.status_code == 201
    activation_id = activate_resp.json()["id"]
    redemption_code = activate_resp.json()["redemption_code"]

    lookup = client.post(
        "/api/partner/redemptions/lookup/",
        data={"redemption_code": redemption_code},
        content_type="application/json",
    )
    tokenized_url = lookup.json()["tokenized_url"]
    token = tokenized_url.split("token=")[1]

    confirm = client.post(f"/api/partner/activations/{activation_id}/confirm-booking/?token={token}")
    assert confirm.status_code == 200
    assert confirm.json()["status"] == "booking_confirmed"

    certificate.refresh_from_db()
    assert certificate.balance_gel == Decimal("300.00")

    redeem = client.post(f"/api/partner/activations/{activation_id}/redeem/?token={token}")
    assert redeem.status_code == 200
    assert redeem.json()["status"] == "redeemed"

    redeem_again = client.post(f"/api/partner/activations/{activation_id}/redeem/?token={token}")
    assert redeem_again.status_code == 200
    assert redeem_again.json()["status"] == "redeemed"

    certificate.refresh_from_db()
    assert certificate.balance_gel == Decimal("180.00")


@pytest.mark.django_db
def test_partner_no_show_requires_comment_for_other(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="wine",
        title="Wine",
        city=city,
        price_gel=Decimal("80.00"),
        is_active=True,
    )

    # `code="other"` сидится data-миграцией 0022_seed_no_show_reasons —
    # используем update_or_create, чтобы не получить IntegrityError на
    # уникальном `code`. Этот тест проверяет именно особую трактовку
    # `code=="other"` в API (см. serializers.py): для неё комментарий
    # обязателен даже при `requires_comment=False`, поэтому намеренно
    # ставим False, чтобы проверить хардкодную проверку, а не валидацию
    # по флагу.
    reason, _ = NoShowReason.objects.update_or_create(
        code="other",
        defaults={
            "title_i18n": {"ru": "Другое", "en": "Other", "ka": "სხვა"},
            "requires_comment": False,
            "is_active": True,
        },
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("180.00"),
        balance_gel=Decimal("180.00"),
        expires_at=timezone.now() + timedelta(days=365),
        selected_experience=experience,
    )

    activate_resp = client.post(f"/api/certificates/{certificate.public_id}/activate/", content_type="application/json")
    activation_id = activate_resp.json()["id"]
    redemption_code = activate_resp.json()["redemption_code"]

    lookup = client.post(
        "/api/partner/redemptions/lookup/",
        data={"redemption_code": redemption_code},
        content_type="application/json",
    )
    token = lookup.json()["tokenized_url"].split("token=")[1]

    confirm = client.post(f"/api/partner/activations/{activation_id}/confirm-booking/?token={token}")
    assert confirm.status_code == 200

    no_show_invalid = client.post(
        f"/api/partner/activations/{activation_id}/no-show/?token={token}",
        data={"reason_id": reason.id},
        content_type="application/json",
    )
    assert no_show_invalid.status_code == 400

    no_show_valid = client.post(
        f"/api/partner/activations/{activation_id}/no-show/?token={token}",
        data={"reason_id": reason.id, "comment": "Клиент не вышел на связь"},
        content_type="application/json",
    )
    assert no_show_valid.status_code == 200
    assert no_show_valid.json()["status"] == "no_show"

    certificate.refresh_from_db()
    assert certificate.balance_gel == Decimal("100.00")


@pytest.mark.django_db
def test_partner_decline_does_not_consume_balance(client):
    city, _ = City.objects.get_or_create(slug="batumi", defaults={"title": "Batumi"})
    experience = Experience.objects.create(
        slug="boat",
        title="Boat",
        city=city,
        price_gel=Decimal("90.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("200.00"),
        balance_gel=Decimal("200.00"),
        expires_at=timezone.now() + timedelta(days=365),
        selected_experience=experience,
    )

    activate_resp = client.post(f"/api/certificates/{certificate.public_id}/activate/", content_type="application/json")
    activation_id = activate_resp.json()["id"]
    redemption_code = activate_resp.json()["redemption_code"]

    lookup = client.post(
        "/api/partner/redemptions/lookup/",
        data={"redemption_code": redemption_code},
        content_type="application/json",
    )
    token = lookup.json()["tokenized_url"].split("token=")[1]

    decline = client.post(
        f"/api/partner/activations/{activation_id}/decline-booking/?token={token}",
        data={"reason": "Нет свободных слотов"},
        content_type="application/json",
    )
    assert decline.status_code == 200
    assert decline.json()["status"] == "booking_declined"

    certificate.refresh_from_db()
    assert certificate.balance_gel == Decimal("200.00")


@pytest.mark.django_db
def test_partner_detail_invalid_token(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="horse-ride",
        title="Horse ride",
        city=city,
        price_gel=Decimal("120.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("200.00"),
        balance_gel=Decimal("200.00"),
        expires_at=timezone.now() + timedelta(days=365),
        selected_experience=experience,
    )

    activate_resp = client.post(f"/api/certificates/{certificate.public_id}/activate/", content_type="application/json")
    activation_id = activate_resp.json()["id"]

    response = client.get(f"/api/partner/activations/{activation_id}/?token=wrong")
    assert response.status_code == 403


@pytest.mark.django_db
def test_partner_reschedule_is_grace_no_burn(client):
    """Перенос брони — мягкая альтернатива no-show: статус остаётся BOOKING_CONFIRMED,
    баланс не списывается, выплата партнёру не встаёт DUE; аудит переноса пишется."""
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="paragliding", title="Paragliding", city=city,
        price_gel=Decimal("150.00"), is_active=True,
    )
    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("300.00"), balance_gel=Decimal("300.00"),
        expires_at=timezone.now() + timedelta(days=365), selected_experience=experience,
    )
    activate_resp = client.post(f"/api/certificates/{certificate.public_id}/activate/", content_type="application/json")
    activation_id = activate_resp.json()["id"]
    redemption_code = activate_resp.json()["redemption_code"]

    token = client.post(
        "/api/partner/redemptions/lookup/",
        data={"redemption_code": redemption_code}, content_type="application/json",
    ).json()["tokenized_url"].split("token=")[1]

    client.post(f"/api/partner/activations/{activation_id}/confirm-booking/?token={token}")

    new_date = (timezone.now() + timedelta(days=10)).isoformat()
    resp = client.post(
        f"/api/partner/activations/{activation_id}/reschedule-booking/?token={token}",
        data={"booking_date": new_date}, content_type="application/json",
    )
    assert resp.status_code == 200

    activation = CertificateActivation.objects.get(id=activation_id)
    certificate.refresh_from_db()
    # grace: без списания баланса и без выплаты партнёру, статус не меняется
    assert activation.status == CertificateActivationStatus.BOOKING_CONFIRMED
    assert certificate.balance_gel == Decimal("300.00")
    assert activation.balance_consumed_at is None
    assert activation.partner_payout_status == "not_due"
    # аудит переноса
    assert activation.booking_rescheduled_at is not None
    assert activation.booking_reschedule_count == 1

    # повторный перенос увеличивает счётчик
    client.post(
        f"/api/partner/activations/{activation_id}/reschedule-booking/?token={token}",
        data={"booking_date": (timezone.now() + timedelta(days=20)).isoformat()},
        content_type="application/json",
    )
    activation.refresh_from_db()
    assert activation.booking_reschedule_count == 2

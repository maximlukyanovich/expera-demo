from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience
from certificates.models import Certificate, CertificateActivation, CertificateActivationStatus


@pytest.fixture(autouse=True)
def _enable_legacy_redeem(settings):
    # Тесты используют legacy redeem-endpoint (по умолчанию выключен) для проверки логики погашения.
    settings.LEGACY_REDEEM_ENABLED = True


@pytest.mark.django_db
def test_certificate_flow_select_and_activate(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    exp_a = Experience.objects.create(
        slug="spa",
        title="SPA",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
    )
    exp_b = Experience.objects.create(
        slug="horse",
        title="Horse",
        city=city,
        price_gel=Decimal("120.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("250.00"),
        balance_gel=Decimal("250.00"),
        expires_at=timezone.now() + timedelta(days=365),
        gifted_experience=exp_a,
        selected_experience=exp_a,
        sender_message="Happy birthday!",
    )

    resp = client.post(
        f"/api/certificates/{certificate.public_id}/select-experience/",
        data={"experience_slug": "horse"},
        content_type="application/json",
    )
    assert resp.status_code == 200
    assert resp.json()["selected_experience"]["slug"] == "horse"

    resp2 = client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )
    assert resp2.status_code == 201
    assert resp2.json()["locked_price_gel"] == "120.00"
    assert resp2.json()["redemption_code"]

    certificate.refresh_from_db()
    assert certificate.gifted_experience_was_replaced is True
    assert certificate.balance_gel == Decimal("250.00")
    assert certificate.selected_experience is None


@pytest.mark.django_db
def test_certificate_cannot_be_activated_before_valid_from(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-future",
        title="SPA Future",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=experience.price_gel,
        balance_gel=experience.price_gel,
        gifted_experience=experience,
        selected_experience=experience,
        valid_from=timezone.now() + timedelta(days=2),
        expires_at=timezone.now() + timedelta(days=365),
    )

    resp = client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )

    assert resp.status_code == 400
    body = resp.json()
    assert body["error"]["code"] == "certificate_not_yet_valid"


@pytest.mark.django_db
def test_certificate_cannot_select_experience_before_valid_from(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    gifted_experience = Experience.objects.create(
        slug="spa-future-select",
        title="SPA Future Select",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
    )
    another_experience = Experience.objects.create(
        slug="quad-future-select",
        title="Quad Future Select",
        city=city,
        price_gel=Decimal("120.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=gifted_experience.price_gel,
        balance_gel=gifted_experience.price_gel,
        gifted_experience=gifted_experience,
        selected_experience=gifted_experience,
        valid_from=timezone.now() + timedelta(days=2),
        expires_at=timezone.now() + timedelta(days=365),
    )

    resp = client.post(
        f"/api/certificates/{certificate.public_id}/select-experience/",
        data={"experience_slug": another_experience.slug},
        content_type="application/json",
    )

    assert resp.status_code == 400
    body = resp.json()
    assert body["error"]["code"] == "certificate_not_yet_valid"

    certificate.refresh_from_db()
    assert certificate.selected_experience_id == gifted_experience.id


@pytest.mark.django_db
def test_certificate_is_visible_before_valid_from(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-visible",
        title="SPA Visible",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=experience.price_gel,
        balance_gel=experience.price_gel,
        gifted_experience=experience,
        selected_experience=experience,
        valid_from=timezone.now() + timedelta(days=2),
        expires_at=timezone.now() + timedelta(days=365),
    )

    resp = client.get(f"/api/certificates/{certificate.public_id}/")
    assert resp.status_code == 200
    assert resp.json()["public_id"] == str(certificate.public_id)

@pytest.mark.django_db
def test_certificate_activation_redeem_success_consumes_balance(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    exp = Experience.objects.create(
        slug="spa",
        title="SPA",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("150.00"),
        balance_gel=Decimal("150.00"),
        expires_at=timezone.now() + timedelta(days=365),
        gifted_experience=exp,
        selected_experience=exp,
    )

    activation_resp = client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )
    assert activation_resp.status_code == 201

    redemption_code = activation_resp.json()["redemption_code"]
    activation_id = activation_resp.json()["id"]

    redeem_resp = client.post(
        f"/api/certificates/activations/{redemption_code}/redeem/",
        content_type="application/json",
    )
    assert redeem_resp.status_code == 200
    assert redeem_resp.json()["status"] == "redeemed"
    assert redeem_resp.json()["redeemed_at"] is not None

    activation = CertificateActivation.objects.get(pk=activation_id)
    certificate.refresh_from_db()

    assert activation.status == CertificateActivationStatus.REDEEMED
    assert activation.balance_consumed_at is not None
    assert certificate.balance_gel == Decimal("50.00")


@pytest.mark.django_db
def test_certificate_activation_redeem_idempotent(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    exp = Experience.objects.create(
        slug="spa-2",
        title="SPA 2",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("150.00"),
        balance_gel=Decimal("150.00"),
        expires_at=timezone.now() + timedelta(days=365),
        gifted_experience=exp,
        selected_experience=exp,
    )

    activation_resp = client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )
    assert activation_resp.status_code == 201
    redemption_code = activation_resp.json()["redemption_code"]

    first = client.post(
        f"/api/certificates/activations/{redemption_code}/redeem/",
        content_type="application/json",
    )
    assert first.status_code == 200

    second = client.post(
        f"/api/certificates/activations/{redemption_code}/redeem/",
        content_type="application/json",
    )
    assert second.status_code == 200

    certificate.refresh_from_db()
    assert certificate.balance_gel == Decimal("50.00")


@pytest.mark.django_db
def test_certificate_activation_redeem_cancelled(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    exp = Experience.objects.create(
        slug="spa-3",
        title="SPA 3",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("150.00"),
        balance_gel=Decimal("150.00"),
        expires_at=timezone.now() + timedelta(days=365),
        gifted_experience=exp,
        selected_experience=exp,
    )

    activation_resp = client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )
    assert activation_resp.status_code == 201

    activation_id = activation_resp.json()["id"]
    redemption_code = activation_resp.json()["redemption_code"]

    activation = CertificateActivation.objects.get(pk=activation_id)
    activation.status = CertificateActivationStatus.CANCELLED
    activation.save(update_fields=["status"])

    response = client.post(
        f"/api/certificates/activations/{redemption_code}/redeem/",
        content_type="application/json",
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "activation_invalid_state"


@pytest.mark.django_db
def test_certificate_activation_blocked_when_previous_in_progress(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    exp = Experience.objects.create(
        slug="quad-bike",
        title="Quad bike",
        city=city,
        price_gel=Decimal("120.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("300.00"),
        balance_gel=Decimal("300.00"),
        expires_at=timezone.now() + timedelta(days=365),
        gifted_experience=exp,
        selected_experience=exp,
    )

    first_activation = client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )
    assert first_activation.status_code == 201

    select_again = client.post(
        f"/api/certificates/{certificate.public_id}/select-experience/",
        data={"experience_slug": exp.slug},
        content_type="application/json",
    )
    assert select_again.status_code == 200

    second_activation = client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )
    assert second_activation.status_code == 400
    assert second_activation.json()["error"]["code"] == "activation_in_progress"

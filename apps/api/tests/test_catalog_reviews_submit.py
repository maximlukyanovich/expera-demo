from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience, Review
from certificates.models import Certificate, CertificateActivation


@pytest.fixture(autouse=True)
def _enable_legacy_redeem(settings):
    # Тест использует legacy redeem-endpoint (по умолчанию выключен) для подготовки redeemed-активации.
    settings.LEGACY_REDEEM_ENABLED = True


@pytest.mark.django_db
def test_review_submit_success_for_redeemed_activation(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-review-test",
        title="SPA review test",
        city=city,
        price_gel=Decimal("120.00"),
        is_active=True,
        is_approved=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("200.00"),
        balance_gel=Decimal("200.00"),
        expires_at=timezone.now() + timedelta(days=365),
        selected_experience=experience,
    )

    activate_response = client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )
    assert activate_response.status_code == 201

    redemption_code = activate_response.json()["redemption_code"]
    redeem_response = client.post(
        f"/api/certificates/activations/{redemption_code}/redeem/",
        content_type="application/json",
    )
    assert redeem_response.status_code == 200

    submit_payload = {
        "certificate_public_id": str(certificate.public_id),
        "activation_id": activate_response.json()["id"],
        "author_name": "Иван",
        "rating": 5,
        "comment": "Отличный опыт",
    }

    submit_response = client.post(
        "/api/catalog/reviews/submit/",
        data=submit_payload,
        content_type="application/json",
    )

    assert submit_response.status_code == 201
    assert submit_response.json()["success"] is True

    review = Review.objects.get(id=submit_response.json()["review_id"])
    assert review.experience_id == experience.id
    assert review.activation is not None
    assert review.activation.status == "redeemed"
    assert review.is_approved is False


@pytest.mark.django_db
def test_review_submit_fails_without_redeemed_activation(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-review-test-no-redeem",
        title="SPA review no redeem",
        city=city,
        price_gel=Decimal("90.00"),
        is_active=True,
        is_approved=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("150.00"),
        balance_gel=Decimal("150.00"),
        expires_at=timezone.now() + timedelta(days=365),
        selected_experience=experience,
    )

    activate_response = client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )
    assert activate_response.status_code == 201

    submit_payload = {
        "certificate_public_id": str(certificate.public_id),
        "activation_id": activate_response.json()["id"],
        "author_name": "Мария",
        "rating": 4,
        "comment": "Нормально",
    }

    response = client.post(
        "/api/catalog/reviews/submit/",
        data=submit_payload,
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "activation_id" in response.json()


@pytest.mark.django_db
def test_review_submit_fails_when_review_for_activation_exists(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-review-duplicate",
        title="SPA review duplicate",
        city=city,
        price_gel=Decimal("110.00"),
        is_active=True,
        is_approved=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("200.00"),
        balance_gel=Decimal("200.00"),
        expires_at=timezone.now() + timedelta(days=365),
        selected_experience=experience,
    )

    activate_response = client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )
    assert activate_response.status_code == 201

    activation = CertificateActivation.objects.get(id=activate_response.json()["id"])
    activation.mark_redeemed()

    Review.objects.create(
        experience=experience,
        activation=activation,
        author_name="Admin",
        rating=5,
        comment="Initial review",
        is_approved=True,
    )

    submit_payload = {
        "certificate_public_id": str(certificate.public_id),
        "activation_id": str(activation.id),
        "author_name": "Повтор",
        "rating": 3,
        "comment": "Повторный отзыв",
    }

    response = client.post(
        "/api/catalog/reviews/submit/",
        data=submit_payload,
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "activation_id" in response.json()


@pytest.mark.django_db
def test_review_submit_in_demo_mode_is_not_persisted(client, settings):
    # Демо-стенд: сценарий отзыва общий для всех посетителей — отзыв не сохраняется,
    # иначе первый же закрывал бы форму остальным до ночного сброса.
    settings.DEMO_MODE = True
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-review-demo",
        title="SPA review demo",
        city=city,
        price_gel=Decimal("120.00"),
        is_active=True,
        is_approved=True,
    )
    certificate = Certificate.objects.create(
        initial_amount_gel=Decimal("200.00"),
        balance_gel=Decimal("200.00"),
        expires_at=timezone.now() + timedelta(days=365),
        selected_experience=experience,
    )
    activate_response = client.post(
        f"/api/certificates/{certificate.public_id}/activate/",
        content_type="application/json",
    )
    assert activate_response.status_code == 201
    activation = CertificateActivation.objects.get(id=activate_response.json()["id"])
    activation.mark_redeemed()

    payload = {
        "certificate_public_id": str(certificate.public_id),
        "activation_id": str(activation.id),
        "author_name": "Demo visitor",
        "rating": 5,
        "comment": "Great",
    }
    for _ in range(2):
        # Второй раз — тот же ответ: отзыва нет, форма остаётся открытой.
        response = client.post("/api/catalog/reviews/submit/", data=payload, content_type="application/json")
        assert response.status_code == 200
        assert response.json() == {"success": True, "created": False, "demo_not_persisted": True}
    assert not Review.objects.filter(activation=activation).exists()

    # Валидация та же, что вне демо.
    invalid = client.post(
        "/api/catalog/reviews/submit/",
        data={**payload, "rating": 9},
        content_type="application/json",
    )
    assert invalid.status_code == 400

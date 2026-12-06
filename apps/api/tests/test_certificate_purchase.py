from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience
from certificates.models import Certificate


def _create_experience():
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug="spa-massage-purchase",
        title="SPA Massage",
        city=city,
        price_gel=Decimal("180.00"),
        is_active=True,
        is_approved=True,
    )


@pytest.mark.django_db
def test_certificate_purchase_creates_certificate(client):
    _create_experience()

    response = client.post(
        "/api/certificates/purchase/",
        data={
            "experience_slug": "spa-massage-purchase",
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
            "locale": "ru",
        },
        content_type="application/json",
    )

    assert response.status_code == 201
    body = response.json()
    assert "public_id" in body
    assert Certificate.objects.filter(public_id=body["public_id"]).exists()


@pytest.mark.django_db
def test_certificate_purchase_requires_captcha_when_enabled(client, settings):
    settings.CAPTCHA_ENABLED = True
    _create_experience()

    response = client.post(
        "/api/certificates/purchase/",
        data={
            "experience_slug": "spa-massage-purchase",
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
            "locale": "ru",
        },
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "captcha_required"
    assert Certificate.objects.count() == 0


@pytest.mark.django_db
def test_certificate_purchase_calls_captcha_verification(client, settings, monkeypatch):
    settings.CAPTCHA_ENABLED = True
    _create_experience()

    called = {"value": False}

    def fake_verify(token, remote_ip=None):
        called["value"] = True

    monkeypatch.setattr("suggestions.services.captcha.verify_captcha_token", fake_verify)

    response = client.post(
        "/api/certificates/purchase/",
        data={
            "experience_slug": "spa-massage-purchase",
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
            "locale": "ru",
            "captcha_token": "token",
        },
        content_type="application/json",
    )

    assert response.status_code == 201
    assert called["value"] is True


@pytest.mark.django_db
def test_certificate_purchase_applies_promo_factor(client):
    """Stub-путь покупки игнорировал акцию и выпускал сертификат по полной цене."""
    experience = _create_experience()
    experience.discount_percent = 25
    experience.promo_valid_until = timezone.now() + timedelta(days=7)
    experience.save(update_fields=["discount_percent", "promo_valid_until"])

    response = client.post(
        "/api/certificates/purchase/",
        data={
            "experience_slug": "spa-massage-purchase",
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
            "locale": "ru",
        },
        content_type="application/json",
    )

    assert response.status_code == 201
    certificate = Certificate.objects.get(public_id=response.json()["public_id"])
    assert certificate.initial_amount_gel == Decimal("135.00")
    assert certificate.selected_experience_price_gel == Decimal("135.00")


@pytest.mark.django_db
def test_purchase_of_open_ended_experience_succeeds(client):
    """Покупка услуги без заданного количества («по договорённости»).

    Снапшот количества в сертификате пустого значения не допускает, а у такой
    комбинации количества нет — раньше это роняло выпуск сертификата на записи.
    Фиксируем единицу: PDF печатает количество только когда оно больше одного,
    поэтому в документе оно и не появится.
    """
    from catalog.models import ExperienceOption

    experience = _create_experience()
    option = ExperienceOption.objects.create(
        experience=experience,
        person_count=None,
        price_gel=Decimal("180.00"),
        is_available=True,
    )

    response = client.post(
        "/api/certificates/purchase/",
        data={
            "experience_slug": experience.slug,
            "experience_option_id": str(option.id),
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
            "locale": "ru",
        },
        content_type="application/json",
    )

    assert response.status_code == 201, response.content
    certificate = Certificate.objects.get(public_id=response.json()["public_id"])
    assert certificate.gifted_experience_person_count == 1
    assert certificate.gifted_experience_variant_snapshot.get("person_count") is None


@pytest.mark.django_db
def test_certificate_purchase_is_closed_with_real_provider(client, settings):
    """Покупка без оплаты — только stub (и демо-стенд). С подключённым провайдером
    сертификат выпускается после оплаты, иначе эндпоинт раздавал бы их бесплатно."""
    settings.PAYMENTS_MODE = "provider"
    settings.PAYMENTS_PROVIDER = "tbc"
    settings.DEMO_MODE = False
    _create_experience()

    response = client.post(
        "/api/certificates/purchase/",
        data={
            "experience_slug": "spa-massage-purchase",
            "buyer_email": "buyer@example.com",
            "recipient_same_as_buyer": True,
        },
        content_type="application/json",
    )

    assert response.status_code == 404
    assert not Certificate.objects.exists()

"""Legacy redeem endpoint: по умолчанию выключен + троттл (Фаза 0.2).

Здесь НЕТ autouse-фикстуры включения флага (в отличие от test_certificates_flow.py) —
проверяем именно выключенное состояние и троттлинг.
"""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience
from certificates.models import Certificate


def _activate_and_get_code(client) -> str:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    exp = Experience.objects.create(
        slug="spa-legacy", title="SPA", city=city, price_gel=Decimal("120.00"),
        is_active=True, is_approved=True,
    )
    cert = Certificate.objects.create(
        initial_amount_gel=Decimal("200.00"), balance_gel=Decimal("200.00"),
        expires_at=timezone.now() + timedelta(days=365), selected_experience=exp,
    )
    activate = client.post(
        f"/api/certificates/{cert.public_id}/activate/", content_type="application/json"
    )
    assert activate.status_code == 201
    return activate.json()["redemption_code"]


@pytest.mark.django_db
def test_legacy_redeem_disabled_by_default_returns_404(client):
    code = _activate_and_get_code(client)
    resp = client.post(
        f"/api/certificates/activations/{code}/redeem/", content_type="application/json"
    )
    assert resp.status_code == 404


@pytest.mark.django_db
def test_legacy_redeem_enabled_works(client, settings):
    settings.LEGACY_REDEEM_ENABLED = True
    code = _activate_and_get_code(client)
    resp = client.post(
        f"/api/certificates/activations/{code}/redeem/", content_type="application/json"
    )
    assert resp.status_code == 200


@pytest.mark.django_db
def test_legacy_redeem_throttled(client, settings, monkeypatch):
    from certificates.throttles import LegacyRedeemRateThrottle

    settings.LEGACY_REDEEM_ENABLED = True
    monkeypatch.setattr(LegacyRedeemRateThrottle, "rate", "1/min", raising=False)

    code = _activate_and_get_code(client)
    first = client.post(
        f"/api/certificates/activations/{code}/redeem/", content_type="application/json"
    )
    assert first.status_code == 200
    second = client.post(
        f"/api/certificates/activations/{code}/redeem/", content_type="application/json"
    )
    assert second.status_code == 429

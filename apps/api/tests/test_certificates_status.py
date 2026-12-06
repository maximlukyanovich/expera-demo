from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from certificates.models import Certificate


@pytest.mark.django_db
def test_certificate_status_active_and_expired(client):
    active = Certificate.objects.create(
        initial_amount_gel=Decimal("100.00"),
        balance_gel=Decimal("100.00"),
        expires_at=timezone.now() + timedelta(days=10),
    )

    expired = Certificate.objects.create(
        initial_amount_gel=Decimal("100.00"),
        balance_gel=Decimal("100.00"),
        expires_at=timezone.now() - timedelta(days=1),
    )

    r1 = client.get(f"/api/certificates/{active.public_id}/")
    assert r1.status_code == 200
    assert r1.json()["status"] == "active"

    r2 = client.get(f"/api/certificates/{expired.public_id}/")
    assert r2.status_code == 200
    assert r2.json()["status"] == "expired"


@pytest.mark.django_db
def test_certificate_status_not_yet_valid(client):
    not_yet_valid = Certificate.objects.create(
        initial_amount_gel=Decimal("100.00"),
        balance_gel=Decimal("100.00"),
        valid_from=timezone.now() + timedelta(days=2),
        expires_at=timezone.now() + timedelta(days=365),
    )

    response = client.get(f"/api/certificates/{not_yet_valid.public_id}/")

    assert response.status_code == 200
    assert response.json()["status"] == "not_yet_valid"

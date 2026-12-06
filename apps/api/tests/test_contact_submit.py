import pytest
from django.core import mail

from suggestions.models import ContactRequest


@pytest.mark.django_db
def test_contact_submit_creates_request(client):
    payload = {
        "name": "Test Client",
        "email": "client@example.com",
        "type": "hello",
        "message": "Хочу уточнить детали по сертификату.",
        "locale": "ru",
    }

    response = client.post(
        "/api/contact/submit/",
        data=payload,
        content_type="application/json",
        HTTP_USER_AGENT="pytest-agent",
        REMOTE_ADDR="127.0.0.1",
    )

    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    assert body["request_type"] == "hello"

    saved = ContactRequest.objects.get(id=body["id"])
    assert saved.name == payload["name"]
    assert saved.email == payload["email"]
    assert saved.request_type == payload["type"]
    assert saved.message == payload["message"]
    assert saved.locale == payload["locale"]
    assert saved.ip_address == "127.0.0.1"
    assert saved.user_agent == "pytest-agent"


@pytest.mark.django_db
def test_contact_submit_sends_email_notification(client, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DEFAULT_FROM_EMAIL = "noreply@expera.ge"
    settings.CONTACT_FORM_NOTIFY_TO = ["support@expera.ge"]

    payload = {
        "name": "Test Client",
        "email": "client@example.com",
        "type": "support",
        "message": "Нужна помощь по активации.",
        "locale": "ru",
    }

    response = client.post(
        "/api/contact/submit/",
        data=payload,
        content_type="application/json",
    )

    assert response.status_code == 201
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["support@expera.ge"]
    assert "New contact request" in mail.outbox[0].subject
    assert "Нужна помощь по активации." in mail.outbox[0].body


@pytest.mark.django_db
def test_contact_submit_rejects_invalid_payload(client):
    payload = {
        "name": "A",
        "email": "not-email",
        "type": "other",
        "message": "hey",
    }

    response = client.post(
        "/api/contact/submit/",
        data=payload,
        content_type="application/json",
    )

    assert response.status_code == 400
    assert ContactRequest.objects.count() == 0


@pytest.mark.django_db
def test_contact_submit_refund_requires_payment_identification(client):
    """Обязательны только данные идентификации платежа; причина — нет."""
    payload = {
        "name": "Refund Tester",
        "email": "buyer@example.com",
        "type": "refund",
        "message": "Прошу вернуть средства за неиспользованный сертификат.",
    }

    response = client.post(
        "/api/contact/submit/",
        data=payload,
        content_type="application/json",
    )

    assert response.status_code == 400
    data = response.json()
    assert "certificate_public_id" in data
    assert "purchase_email" in data
    # Причина обращения обязательной НЕ является: при законном отказе в течение
    # 14 дней потребитель не обязан её указывать.
    assert "refund_reason_category" not in data
    assert ContactRequest.objects.count() == 0


@pytest.mark.django_db
def test_contact_submit_refund_success(client):
    payload = {
        "name": "Refund Tester",
        "email": "buyer@example.com",
        "type": "refund",
        "message": "Прошу вернуть средства за неиспользованный сертификат.",
        "certificate_public_id": "abc123-def",
        "purchase_email": "buyer@example.com",
        "purchase_date": "2026-03-01",
        "purchase_amount_gel": "250.00",
        "refund_reason_category": "not_received",
    }

    response = client.post(
        "/api/contact/submit/",
        data=payload,
        content_type="application/json",
    )

    assert response.status_code == 201
    saved = ContactRequest.objects.get(id=response.json()["id"])
    assert saved.request_type == "refund"
    assert saved.certificate_public_id == "abc123-def"
    assert saved.purchase_email == "buyer@example.com"
    assert saved.refund_reason_category == "not_received"
    assert str(saved.purchase_amount_gel) == "250.00"


@pytest.mark.django_db
def test_contact_submit_refund_accepts_statutory_withdrawal(client):
    """14-дневный законный отказ — валидная причина возврата (FU2)."""
    payload = {
        "name": "Withdrawal Tester",
        "email": "buyer@example.com",
        "type": "refund",
        "message": "Отказываюсь от договора в течение 14 дней.",
        "certificate_public_id": "abc123-def",
        "purchase_email": "buyer@example.com",
        "purchase_date": "2026-03-01",
        "purchase_amount_gel": "250.00",
        "refund_reason_category": "statutory_withdrawal",
    }

    response = client.post(
        "/api/contact/submit/",
        data=payload,
        content_type="application/json",
    )

    assert response.status_code == 201
    saved = ContactRequest.objects.get(id=response.json()["id"])
    assert saved.refund_reason_category == "statutory_withdrawal"


@pytest.mark.django_db
def test_contact_submit_partners_requires_company_name(client):
    payload = {
        "name": "Partner Tester",
        "email": "partner@example.com",
        "type": "partners",
        "message": "Хотим подключиться к платформе.",
    }

    response = client.post(
        "/api/contact/submit/",
        data=payload,
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "company_name" in response.json()
    assert ContactRequest.objects.count() == 0


@pytest.mark.django_db
def test_contact_submit_requires_captcha_when_enabled(client, settings):
    settings.CAPTCHA_ENABLED = True

    payload = {
        "name": "Test Client",
        "email": "client@example.com",
        "type": "hello",
        "message": "Хочу уточнить детали по сертификату.",
    }

    response = client.post(
        "/api/contact/submit/",
        data=payload,
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "captcha_required"
    assert ContactRequest.objects.count() == 0


@pytest.mark.django_db
def test_contact_submit_calls_captcha_verification(client, settings, monkeypatch):
    settings.CAPTCHA_ENABLED = True

    called = {"value": False}

    def fake_verify(token, remote_ip=None):
        called["value"] = True

    monkeypatch.setattr("suggestions.services.captcha.verify_captcha_token", fake_verify)

    payload = {
        "name": "Test Client",
        "email": "client@example.com",
        "type": "hello",
        "message": "Хочу уточнить детали по сертификату.",
        "captcha_token": "token",
    }

    response = client.post(
        "/api/contact/submit/",
        data=payload,
        content_type="application/json",
    )

    assert response.status_code == 201
    assert called["value"] is True
    assert ContactRequest.objects.count() == 1


@pytest.mark.django_db
def test_contact_submit_refund_accepts_request_without_reason(client):
    """Отказ без указания причины проходит: закон не позволяет требовать
    объяснение как условие подачи запроса на возврат."""
    payload = {
        "name": "Refund Tester",
        "email": "buyer@example.com",
        "type": "refund",
        "message": "Прошу вернуть средства за неиспользованный сертификат.",
        "certificate_public_id": "abc123-def",
        "purchase_email": "buyer@example.com",
    }

    response = client.post(
        "/api/contact/submit/",
        data=payload,
        content_type="application/json",
    )

    assert response.status_code == 201, response.content
    created = ContactRequest.objects.get()
    assert created.refund_reason_category == ""

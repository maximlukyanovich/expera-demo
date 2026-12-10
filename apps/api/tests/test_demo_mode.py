"""Демо-стенд (DEMO_MODE): эндпоинты демо-меню, seed_demo, подписание без сохранения,
закрытая stub-покупка вне stub/демо и fail-fast в settings."""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.urls import reverse

from agreements.models import AgreementStatus, OperatorProfile, PartnerAgreement
from catalog.models import City, Experience
from certificates.models import Certificate, CertificateActivation, PartnerAccessToken
from demo.management.commands.seed_demo import (
    DEMO_OPERATOR_PHONE,
    DEMO_OPERATOR_SIGNATURE,
    DEMO_PARTNER_SIGNATURE,
)
from demo.models import DemoLink, DemoLinkGroup
from tests.test_agreements_flow import TINY_PNG_B64, _ensure_templates_and_operator

API_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def _isolated_media_root(tmp_path, settings):
    """Файлы (PDF, подписи) пишутся во временную директорию, а не в общее хранилище."""
    settings.MEDIA_ROOT = str(tmp_path)
    settings.STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
    settings.CAPTCHA_ENABLED = False


@pytest.fixture
def demo_on(settings):
    settings.DEMO_MODE = True
    settings.PAYMENTS_MODE = "provider"
    settings.PAYMENTS_PROVIDER = "sandbox"


@pytest.fixture
def demo_off(settings):
    settings.DEMO_MODE = False


def _require_weasyprint():
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")


def _purchase(client, slug: str = "demo-spa") -> Certificate:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    Experience.objects.get_or_create(
        slug=slug,
        defaults={
            "title": "Demo SPA",
            "city": city,
            "price_gel": Decimal("100.00"),
            "is_active": True,
            "is_approved": True,
        },
    )
    response = client.post(
        "/api/certificates/purchase/",
        data={"experience_slug": slug, "buyer_email": "buyer@example.com", "recipient_same_as_buyer": True},
        content_type="application/json",
    )
    assert response.status_code == 201, response.content
    return Certificate.objects.get(public_id=response.json()["public_id"])


# --- ссылки демо-меню -----------------------------------------------------


@pytest.mark.django_db
def test_links_endpoint_is_404_without_demo_mode(client, demo_off):
    DemoLink.objects.create(key="checkout", group=DemoLinkGroup.BUYER, path="/checkout")
    assert client.get("/api/demo/links/").status_code == 404


@pytest.mark.django_db
def test_links_endpoint_lists_links_in_demo_mode(client, demo_on):
    DemoLink.objects.create(key="agreement-draft", group=DemoLinkGroup.PARTNER, path="/partner/sign/x", sort_order=1)
    DemoLink.objects.create(key="checkout", group=DemoLinkGroup.BUYER, path="/checkout", sort_order=0)

    response = client.get("/api/demo/links/")

    assert response.status_code == 200
    assert response.json() == [
        {"key": "checkout", "group": "buyer", "path": "/checkout", "meta": {}},
        {"key": "agreement-draft", "group": "partner", "path": "/partner/sign/x", "meta": {}},
    ]


# --- ссылка в кабинет партнёра ------------------------------------------------


@pytest.mark.django_db
def test_partner_link_is_404_without_demo_mode(client, settings):
    certificate = _purchase(client)
    settings.DEMO_MODE = False
    url = reverse("demo-partner-link", kwargs={"public_id": certificate.public_id})
    assert client.post(url).status_code == 404


@pytest.mark.django_db
def test_partner_link_requires_activation(client, demo_on):
    certificate = _purchase(client)
    url = reverse("demo-partner-link", kwargs={"public_id": certificate.public_id})

    response = client.post(url)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "not_activated"


@pytest.mark.django_db
def test_partner_link_issues_working_token_for_latest_activation(client, demo_on):
    certificate = _purchase(client)
    activate = client.post(f"/api/certificates/{certificate.public_id}/activate/", content_type="application/json")
    assert activate.status_code in (200, 201), activate.content
    activation = CertificateActivation.objects.get(certificate=certificate)

    response = client.post(reverse("demo-partner-link", kwargs={"public_id": certificate.public_id}))

    assert response.status_code == 200
    path = response.json()["path"]
    prefix = f"/partner/activation/{activation.id}?token="
    assert path.startswith(prefix)
    assert PartnerAccessToken.resolve_token(activation, path[len(prefix):]) is not None


# --- stub-покупка ---------------------------------------------------------


@pytest.mark.django_db
def test_stub_purchase_stays_open_in_demo_mode_with_sandbox(client, demo_on):
    assert _purchase(client).pk is not None


# --- подписание соглашения ---------------------------------------------------


def _sign(client, raw_token: str):
    return client.post(
        reverse("agreement-sign", kwargs={"token": raw_token}),
        data=json.dumps({
            "partner_legal_name": "Acme LLC",
            "partner_tax_id": "405123456",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "partner_name": "Acme Signed",
            "company_name": "Acme LLC",
            "email": "hi@acme.test",
            "agreed": True,
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )


@pytest.mark.django_db
def test_demo_sign_returns_pdf_and_persists_nothing(client, demo_on):
    _require_weasyprint()
    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Initial", commission_percent="10")

    response = _sign(client, raw)

    assert response.status_code == 200, response.content
    payload = response.json()
    assert payload["status"] == "signed"
    assert payload["signed_pdf_url"] == ""
    assert base64.b64decode(payload["demo_pdf_base64"]).startswith(b"%PDF")
    # Имя для скачивания — по образцу сохранённого договора, а не UUID blob-ссылки.
    assert payload["demo_pdf_filename"].startswith("expera-agreement-acme-llc-acme-llc-")
    assert payload["demo_pdf_filename"].endswith(".pdf")

    agreement.refresh_from_db()
    assert agreement.status == AgreementStatus.DRAFT
    assert agreement.signed_at is None
    assert not agreement.signed_pdf
    assert not agreement.signature_image
    # Повторное подписание той же ссылкой работает: состояние не сохранилось.
    assert _sign(client, raw).status_code == 200


@pytest.mark.django_db
def test_sign_without_demo_mode_has_no_inline_pdf(client, demo_off):
    _require_weasyprint()
    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Initial", commission_percent="10")

    payload = _sign(client, raw).json()

    assert "demo_pdf_base64" not in payload
    assert "demo_pdf_filename" not in payload
    agreement.refresh_from_db()
    assert agreement.status == AgreementStatus.SIGNED


# --- seed_demo ------------------------------------------------------------


@pytest.mark.django_db
def test_seed_demo_refuses_without_demo_mode(demo_off):
    with pytest.raises(CommandError):
        call_command("seed_demo")


@pytest.mark.django_db
# Стенд показывает voucher mode (как был настроен прод), но сид должен работать и без него.
@pytest.mark.parametrize("voucher_mode", [True, False])
def test_seed_demo_builds_scenarios_and_resets_on_rerun(client, demo_on, settings, voucher_mode):
    settings.CERTIFICATE_VOUCHER_MODE = voucher_mode
    _require_weasyprint()
    _ensure_templates_and_operator()

    call_command("seed_demo")

    links = {link.key: link for link in DemoLink.objects.all()}
    assert set(links) == {
        "checkout",
        "certificate-scheduled",
        "certificate-redeemed",
        "certificate-review",
        "certificate-expired",
        "agreement-draft",
        "agreement-signed",
    }
    certificate_count = Certificate.objects.count()
    assert certificate_count == 3
    assert CertificateActivation.objects.filter(status="redeemed").count() == 1

    draft_token = links["agreement-draft"].path.rsplit("/", 1)[-1]
    signed_token = links["agreement-signed"].path.rsplit("/", 1)[-1]
    assert PartnerAgreement.objects.get(token=draft_token).status == AgreementStatus.DRAFT
    assert PartnerAgreement.objects.get(token=signed_token).status == AgreementStatus.SIGNED
    # Реальный номер оператора не должен попасть ни на сайт, ни в демо-договор.
    assert OperatorProfile.get_solo().phone == DEMO_OPERATOR_PHONE
    # Подпись платформы — демо-росчерк; поставлена до подписания, так что попала в его PDF.
    operator = OperatorProfile.get_solo()
    signature_name = operator.signature.name
    with operator.signature.open("rb") as fh:
        assert fh.read() == DEMO_OPERATOR_SIGNATURE.read_bytes()
    assert operator.updated_at <= PartnerAgreement.objects.get(token=signed_token).signed_at
    # Подпись партнёра — демо-росчерк «Partner» из ассетов, без изменений.
    with PartnerAgreement.objects.get(token=signed_token).signature_image.open("rb") as fh:
        assert fh.read() == DEMO_PARTNER_SIGNATURE.read_bytes()

    # Посетитель купил сертификат — повторный сид убирает его вместе со старыми сценариями.
    _purchase(client, slug=Experience.objects.filter(is_active=True).first().slug)
    call_command("seed_demo", "--skip-catalog")

    assert Certificate.objects.count() == certificate_count
    assert PartnerAgreement.objects.count() == 2
    assert DemoLink.objects.count() == len(links)
    # Ночной сброс не перезаливает подпись.
    assert OperatorProfile.get_solo().signature.name == signature_name


# --- fail-fast в settings -------------------------------------------------


@pytest.mark.parametrize(
    "env, message",
    [
        ({"DJANGO_ENV": "production", "PAYMENTS_MODE": "provider", "PAYMENTS_PROVIDER": "tbc"}, "DEMO_MODE=1 запрещён"),
        ({"DJANGO_ENV": "staging", "PAYMENTS_MODE": "provider", "PAYMENTS_PROVIDER": "tbc"}, "оплата только через"),
    ],
)
def test_settings_fail_fast_for_unsafe_demo(env, message):
    result = subprocess.run(
        [sys.executable, "-c", "import django; django.setup()"],
        cwd=API_DIR,
        env={**os.environ, "DJANGO_SETTINGS_MODULE": "gifts_api.settings", "DEMO_MODE": "1", **env},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode != 0
    assert message in result.stderr


# --- фото демо-каталога и ночной сброс ------------------------------------------


def _experience(slug: str, **extra) -> Experience:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug, title=slug, city=city, price_gel=Decimal("100.00"), is_active=True, is_approved=True, **extra
    )


@pytest.mark.django_db
def test_seed_demo_media_refuses_without_demo_mode(demo_off):
    with pytest.raises(CommandError):
        call_command("seed_demo_media")


@pytest.mark.django_db
def test_seed_demo_media_fills_empty_galleries_only(demo_on):
    from catalog.models import ExperienceMedia

    fresh = _experience("boat-trip-batumi", cover_image_url="https://picsum.photos/seed/boat/1200/800")
    edited = _experience("zipline-park")
    ExperienceMedia.objects.create(experience=edited, media_type="photo", file="experiences/media/own.webp")

    call_command("seed_demo_media")

    from demo.management.commands.seed_demo_media import FIXTURES_DIR

    fresh.refresh_from_db()
    assert fresh.media.count() == len(list(FIXTURES_DIR.glob("boat-trip-batumi-*.webp")))
    assert fresh.media.count() >= 2
    # Случайная обложка picsum из seed_catalog снята — обложкой становится первое фото.
    assert fresh.cover_image_url == ""
    # Галерею, собранную в админке, команда не трогает.
    assert list(edited.media.values_list("file", flat=True)) == ["experiences/media/own.webp"]


def test_reset_task_runs_seed_demo_without_catalog(monkeypatch):
    from demo import tasks

    calls = []
    monkeypatch.setattr(tasks, "call_command", lambda *args: calls.append(args))

    tasks.reset_demo_stand()

    assert calls == [("seed_demo", "--skip-catalog")]

"""Тесты для signing flow партнёрских соглашений."""
from __future__ import annotations

import json
from datetime import timedelta

import pytest
from django.core.files.base import ContentFile
from django.urls import reverse
from django.utils import timezone

from agreements.models import (
    AgreementLanguage,
    AgreementStatus,
    AgreementTemplate,
    OperatorProfile,
    PartnerAgreement,
)
from agreements.pdf import build_agreement_pdf_context


@pytest.fixture(autouse=True)
def _isolated_media_root(tmp_path, settings):
    """Изолированная media-директория для каждого теста (FileField сохраняет туда)."""
    settings.MEDIA_ROOT = str(tmp_path)
    settings.STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }


# 1x1 PNG в base64 — самый простой валидный image для теста подписи.
TINY_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "YAAAAAYAAjCB0C8AAAAASUVORK5CYII="
)


def _ensure_templates_and_operator() -> None:
    # Шаблоны должны быть seed'нуты миграцией 0002, но на всякий случай — проверим.
    if not AgreementTemplate.objects.filter(language=AgreementLanguage.EN, is_active=True).exists():
        AgreementTemplate.objects.create(
            language=AgreementLanguage.EN,
            version=1,
            content=(
                "# Test EN\n\nParty: {{ partner_legal_name }}"
                "{% if partner_tax_id %}, ID {{ partner_tax_id }}{% endif %}"
                "{% if partner_name %}, represented by {{ partner_name }}{% endif %}\n"
            ),
            is_active=True,
        )
    if not AgreementTemplate.objects.filter(language=AgreementLanguage.RU, is_active=True).exists():
        AgreementTemplate.objects.create(
            language=AgreementLanguage.RU,
            version=1,
            content=(
                "# Тест RU\n\nСторона: {{ partner_legal_name }}"
                "{% if partner_tax_id %}, ID {{ partner_tax_id }}{% endif %}"
                "{% if partner_name %}, в лице {{ partner_name }}{% endif %}\n"
            ),
            is_active=True,
        )
    OperatorProfile.get_solo()


@pytest.mark.django_db
def test_issue_creates_token_and_resolve_works():
    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Acme", commission_percent="10")
    assert agreement.status == AgreementStatus.DRAFT
    assert agreement.token == raw
    assert len(raw) >= 40

    found = PartnerAgreement.resolve_token(raw)
    assert found is not None
    assert found.pk == agreement.pk

    # Невалидный токен не должен проходить.
    assert PartnerAgreement.resolve_token("totally-bogus") is None
    assert PartnerAgreement.resolve_token("") is None


@pytest.mark.django_db
def test_issue_with_named_template_uses_that_set():
    """`PartnerAgreement.issue(template_name=...)` подбирает активные шаблоны
    из указанного набора, а не из «default»."""
    _ensure_templates_and_operator()
    custom_en = AgreementTemplate.objects.create(
        name="partner-x",
        label="Partner X особый",
        language=AgreementLanguage.EN,
        version=1,
        content="# Custom EN for partner X\n\nName: {{ partner_name }}\n",
        is_active=True,
    )
    custom_ru = AgreementTemplate.objects.create(
        name="partner-x",
        language=AgreementLanguage.RU,
        version=1,
        content="# Кастом RU для partner X\n\nИмя: {{ partner_name }}\n",
        is_active=True,
    )

    agreement, _raw = PartnerAgreement.issue(
        partner_name="Acme",
        commission_percent="10",
        template_name="partner-x",
    )
    assert agreement.template_name == "partner-x"
    assert agreement.template_en_id == custom_en.id
    assert agreement.template_ru_id == custom_ru.id


@pytest.mark.django_db
def test_issue_default_template_name_is_default():
    """Без явного `template_name` используется «default»; кастомные наборы не вмешиваются."""
    _ensure_templates_and_operator()
    AgreementTemplate.objects.create(
        name="partner-x",
        language=AgreementLanguage.EN,
        version=1,
        content="# Custom EN — should not be picked\n",
        is_active=True,
    )

    agreement, _raw = PartnerAgreement.issue(partner_name="Acme")
    assert agreement.template_name == "default"
    assert agreement.template_en.name == "default"


@pytest.mark.django_db
def test_issue_raises_when_named_set_has_no_active_en_template():
    """Если в кастомном наборе нет активного EN-шаблона — `issue` падает с понятной ошибкой."""
    _ensure_templates_and_operator()
    with pytest.raises(ValueError, match="partner-x"):
        PartnerAgreement.issue(partner_name="Acme", template_name="partner-x")


@pytest.mark.django_db
def test_sign_url_path_returns_relative_url():
    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Acme")
    assert agreement.sign_url_path == f"/partner/sign/{raw}"


@pytest.mark.django_db
def test_regenerate_token_invalidates_old_link():
    _ensure_templates_and_operator()
    agreement, old_raw = PartnerAgreement.issue(partner_name="Acme")
    new_raw = agreement.regenerate_token()

    assert new_raw != old_raw
    assert PartnerAgreement.resolve_token(old_raw) is None
    assert PartnerAgreement.resolve_token(new_raw) is not None


@pytest.mark.django_db
def test_regenerate_token_blocked_after_signing(client):
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")

    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Acme")
    url = reverse("agreement-sign", kwargs={"token": raw})
    response = client.post(
        url,
        data=json.dumps({
            "partner_legal_name": "Acme LLC",
            "partner_tax_id": "405123456",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "partner_name": "Acme Signed",
            "agreed": True,
            "email": "hi@acme.test",
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )
    assert response.status_code == 200
    agreement.refresh_from_db()

    with pytest.raises(ValueError):
        agreement.regenerate_token()


@pytest.mark.django_db
def test_get_detail_returns_prefill_and_content(client):
    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(
        partner_legal_name="Acme LLC",
        partner_tax_id="405123456",
        partner_name="Acme",
        company_name="Acme LLC",
        email="hi@acme.test",
        commission_percent="12",
    )
    url = reverse("agreement-detail", kwargs={"token": raw})
    response = client.get(url)
    assert response.status_code == 200, response.content
    data = response.json()

    assert data["status"] == "draft"
    assert data["partner_legal_name"] == "Acme LLC"
    assert data["partner_tax_id"] == "405123456"
    assert data["partner_name"] == "Acme"
    assert data["company_name"] == "Acme LLC"
    assert data["commission_percent"] == "12"
    # Для draft контент содержит literal-маркеры — фронт подставляет live-значения.
    assert "{{partner_legal_name}}" in data["content"]["en"]
    assert "{{partner_tax_id}}" in data["content"]["en"]
    assert "{{partner_name}}" in data["content"]["en"]
    assert "{{company_name}}" in data["content"]["en"]
    assert data["operator_legal_name"]
    assert data["platform_name"]


@pytest.mark.django_db
def test_get_detail_404_for_invalid_token(client):
    _ensure_templates_and_operator()
    url = reverse("agreement-detail", kwargs={"token": "definitely-not-a-real-token"})
    response = client.get(url)
    assert response.status_code == 404


@pytest.mark.django_db
def test_get_detail_404_for_expired_token(client):
    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Acme")
    agreement.expires_at = timezone.now() - timedelta(days=1)
    agreement.save(update_fields=["expires_at"])

    url = reverse("agreement-detail", kwargs={"token": raw})
    response = client.get(url)
    assert response.status_code == 404


@pytest.mark.django_db
def test_signed_agreement_stays_accessible_after_token_expiry(client):
    """Истёкший TTL не должен закрывать доступ к уже подписанному договору:
    ссылка остаётся рабочей и отдаёт signed-state с PDF, а подписать по ней
    повторно нельзя."""
    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Acme")
    agreement.status = AgreementStatus.SIGNED
    agreement.signed_partner_name = "Acme Signed"
    agreement.signed_at = timezone.now() - timedelta(days=90)
    agreement.snapshot_content = "# Signed EN"
    agreement.expires_at = timezone.now() - timedelta(days=1)
    agreement.signed_pdf.save(f"{agreement.pk}.pdf", ContentFile(b"%PDF-1.4 test"), save=True)

    detail = client.get(reverse("agreement-detail", kwargs={"token": raw}))
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["status"] == AgreementStatus.SIGNED
    assert payload["signed_pdf_url"]

    download = client.get(reverse("agreement-download", kwargs={"token": raw}))
    assert download.status_code == 200
    assert download["Content-Type"].startswith("application/pdf")

    sign = client.post(
        reverse("agreement-sign", kwargs={"token": raw}),
        data=json.dumps({
            "partner_legal_name": "Someone Else LLC",
            "partner_tax_id": "405123456",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "partner_name": "Someone Else",
            "agreed": True,
            "email": "hi@acme.test",
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )
    assert sign.status_code == 409


@pytest.mark.django_db
def test_preview_returns_pdf(client):
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")

    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Acme", commission_percent="10")
    url = reverse("agreement-preview", kwargs={"token": raw})

    response = client.post(
        url,
        data=json.dumps({
            "partner_legal_name": "Acme LLC",
            "partner_tax_id": "405123456",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "partner_name": "Acme Signed",
            "company_name": "Acme LLC",
            "email": "hi@acme.test",
            "commission_percent": "12",
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )
    assert response.status_code == 200, response.content
    assert response["Content-Type"].startswith("application/pdf")
    assert response.content[:4] == b"%PDF"

    # Состояние не меняется.
    agreement.refresh_from_db()
    assert agreement.status == AgreementStatus.DRAFT
    assert not agreement.signed_pdf


@pytest.mark.django_db
def test_sign_finalizes_agreement(client):
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")

    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Initial", commission_percent="10")
    url = reverse("agreement-sign", kwargs={"token": raw})

    response = client.post(
        url,
        data=json.dumps({
            "partner_legal_name": "Acme LLC",
            "partner_tax_id": "405123456",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "partner_name": "Acme Signed",
            "company_name": "Acme LLC",
            "email": "hi@acme.test",
            "commission_percent": "12",
            "agreed": True,
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )
    assert response.status_code == 200, response.content
    payload = response.json()
    assert payload["status"] == "signed"
    assert payload["signed_pdf_url"]

    agreement.refresh_from_db()
    assert agreement.status == AgreementStatus.SIGNED
    assert agreement.signed_partner_legal_name == "Acme LLC"
    assert agreement.signed_partner_tax_id == "405123456"
    assert agreement.signed_partner_name == "Acme Signed"
    assert agreement.signed_company_name == "Acme LLC"
    assert agreement.signed_email == "hi@acme.test"
    assert agreement.signed_at is not None
    assert agreement.signed_pdf
    assert agreement.signature_image
    assert "Acme Signed" in agreement.snapshot_content
    assert "405123456" in agreement.snapshot_content


@pytest.mark.django_db
@pytest.mark.parametrize(
    "missing_field",
    ["partner_legal_name", "partner_tax_id", "partner_legal_address"],
)
def test_sign_requires_party_identification(client, missing_field):
    """Сторону договора идентифицируют юр. наименование и идентификационный номер,
    юр. адрес обязателен для раскрытия продавца — без любого из них подписание
    невозможно."""
    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue()
    payload = {
        "partner_legal_name": "Acme LLC",
        "partner_tax_id": "405123456",
        "partner_legal_address": "Tbilisi, Example st. 1",
        "partner_name": "Acme Signed",
        "agreed": True,
        "email": "hi@acme.test",
        "signature_base64": TINY_PNG_B64,
    }
    payload.pop(missing_field)

    response = client.post(
        reverse("agreement-sign", kwargs={"token": raw}),
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert response.status_code == 400
    assert missing_field in response.json()

    agreement.refresh_from_db()
    assert agreement.status == AgreementStatus.DRAFT


@pytest.mark.django_db
def test_sign_without_signatory_falls_back_to_legal_name(client):
    """Индивидуальный предприниматель подписывает сам: поле подписанта пустое,
    блок «в лице …» в тексте не появляется, а в отметке о подписании стоит
    юридическое наименование стороны."""
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")

    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue()

    response = client.post(
        reverse("agreement-sign", kwargs={"token": raw}),
        data=json.dumps({
            "partner_legal_name": "Nino Beridze IE",
            "partner_tax_id": "01001012345",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "agreed": True,
            "email": "hi@acme.test",
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )
    assert response.status_code == 200, response.content

    agreement.refresh_from_db()
    assert agreement.signed_partner_name == ""
    assert agreement.signed_partner_legal_name == "Nino Beridze IE"
    assert "Nino Beridze IE" in agreement.snapshot_content
    assert "represented by" not in agreement.snapshot_content

    ctx = build_agreement_pdf_context(
        template=agreement.template_en,
        partner_name=agreement.signed_partner_name,
        company_name=agreement.signed_company_name,
        email="",
        commission_percent=agreement.commission_percent,
        operator=OperatorProfile.get_solo(),
        partner_signature_base64=None,
        signed_at=agreement.signed_at,
        partner_legal_name=agreement.signed_partner_legal_name,
        partner_tax_id=agreement.signed_partner_tax_id,
    )
    # В блоке подписей сторона стоит один раз, без дублирующей строки подписанта.
    assert ctx.partner_legal_name == "Nino Beridze IE"
    assert ctx.partner_signatory == ""
    assert ctx.partner_tax_id == "01001012345"
    assert "Nino Beridze IE" in ctx.signed_at_text


@pytest.mark.django_db
def test_sign_twice_returns_409(client):
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")

    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Acme")
    url = reverse("agreement-sign", kwargs={"token": raw})
    body = json.dumps({
        "partner_legal_name": "Acme LLC",
        "partner_tax_id": "405123456",
        "partner_legal_address": "Tbilisi, Example st. 1",
        "partner_name": "Acme Signed",
        "company_name": "",
        "email": "hi@acme.test",
        "commission_percent": "10",
        "agreed": True,
        "signature_base64": TINY_PNG_B64,
    })

    first = client.post(url, data=body, content_type="application/json")
    assert first.status_code == 200, first.content

    second = client.post(url, data=body, content_type="application/json")
    assert second.status_code == 409


@pytest.mark.django_db
def test_sign_requires_agreed_true(client):
    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Acme")
    url = reverse("agreement-sign", kwargs={"token": raw})

    response = client.post(
        url,
        data=json.dumps({
            "partner_legal_name": "Acme LLC",
            "partner_tax_id": "405123456",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "partner_name": "Acme Signed",
            "agreed": False,
            "email": "hi@acme.test",
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )
    assert response.status_code == 400
    agreement.refresh_from_db()
    assert agreement.status == AgreementStatus.DRAFT


@pytest.mark.django_db
def test_download_returns_pdf_after_signing(client):
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")

    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Acme")

    sign_url = reverse("agreement-sign", kwargs={"token": raw})
    client.post(
        sign_url,
        data=json.dumps({
            "partner_legal_name": "Acme LLC",
            "partner_tax_id": "405123456",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "partner_name": "Acme Signed",
            "agreed": True,
            "email": "hi@acme.test",
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )

    download_url = reverse("agreement-download", kwargs={"token": raw})
    response = client.get(download_url)
    assert response.status_code == 200
    assert response["Content-Type"].startswith("application/pdf")
    body = b"".join(response.streaming_content) if response.streaming else response.content
    assert body[:4] == b"%PDF"


@pytest.mark.django_db
def test_download_404_when_not_signed(client):
    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Acme")
    url = reverse("agreement-download", kwargs={"token": raw})
    response = client.get(url)
    assert response.status_code == 404


@pytest.mark.django_db
def test_signed_content_is_frozen_against_template_edits(client):
    """После подписания GET возвращает snapshot, а не свежерендеренный шаблон.

    Если оператор изменит активный шаблон (текст договора), уже подписанный
    договор должен показывать ровно ту версию, на которой стоит подпись.
    """
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")

    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue(partner_name="Acme")

    sign_url = reverse("agreement-sign", kwargs={"token": raw})
    sign_response = client.post(
        sign_url,
        data=json.dumps({
            "partner_legal_name": "Acme LLC",
            "partner_tax_id": "405123456",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "partner_name": "Acme Signed",
            "agreed": True,
            "email": "hi@acme.test",
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )
    assert sign_response.status_code == 200, sign_response.content

    agreement.refresh_from_db()
    template_en = agreement.template_en
    template_en.content = "# COMPLETELY DIFFERENT TEXT\n\nNew content"
    template_en.save(update_fields=["content"])

    detail_url = reverse("agreement-detail", kwargs={"token": raw})
    detail = client.get(detail_url).json()

    # Snapshot жив: в ответе старый текст, нового нет.
    assert "Acme Signed" in detail["content"]["en"]
    assert "COMPLETELY DIFFERENT TEXT" not in detail["content"]["en"]


@pytest.mark.django_db
def test_sign_saves_legal_address_to_partner(client):
    """Юр. адрес из формы подписания сохраняется на соглашении и в карточке
    партнёра — он источник блока «Данные продавца» на чекауте."""
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")

    from catalog.models import Partner

    _ensure_templates_and_operator()
    partner = Partner.objects.create(name="Acme Spa", email="p@example.com")
    agreement, raw = PartnerAgreement.issue(partner=partner)

    response = client.post(
        reverse("agreement-sign", kwargs={"token": raw}),
        data=json.dumps({
            "partner_legal_name": "Acme LLC",
            "partner_tax_id": "405123456",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "agreed": True,
            "email": "hi@acme.test",
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )
    assert response.status_code == 200, response.content

    agreement.refresh_from_db()
    assert agreement.signed_partner_legal_address == "Tbilisi, Example st. 1"
    partner.refresh_from_db()
    assert partner.legal_address == "Tbilisi, Example st. 1"


@pytest.mark.django_db
def test_sign_requires_email(client):
    """Email — рабочий канал связи с партнёром, без него подписание не проходит."""
    _ensure_templates_and_operator()
    agreement, raw = PartnerAgreement.issue()

    response = client.post(
        reverse("agreement-sign", kwargs={"token": raw}),
        data=json.dumps({
            "partner_legal_name": "Acme LLC",
            "partner_tax_id": "405123456",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "agreed": True,
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "email" in response.json()

    agreement.refresh_from_db()
    assert agreement.status == AgreementStatus.DRAFT


@pytest.mark.django_db
def test_preview_does_not_require_email(client):
    """Превью — только просмотр документа, адрес там ещё не нужен."""
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")

    _ensure_templates_and_operator()
    _agreement, raw = PartnerAgreement.issue()

    response = client.post(
        reverse("agreement-preview", kwargs={"token": raw}),
        data=json.dumps({
            "partner_legal_name": "Acme LLC",
            "partner_tax_id": "405123456",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )

    assert response.status_code == 200, response.content


@pytest.mark.django_db
def test_sign_saves_email_to_partner_without_one(client):
    """Партнёра можно завести без email — адрес из формы подписания попадает в карточку."""
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")

    from catalog.models import Partner

    _ensure_templates_and_operator()
    partner = Partner.objects.create(name="Acme Spa")
    _agreement, raw = PartnerAgreement.issue(partner=partner, email=partner.email)

    response = client.post(
        reverse("agreement-sign", kwargs={"token": raw}),
        data=json.dumps({
            "partner_legal_name": "Acme LLC",
            "partner_tax_id": "405123456",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "email": "signed@acme.test",
            "agreed": True,
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )
    assert response.status_code == 200, response.content

    partner.refresh_from_db()
    assert partner.email == "signed@acme.test"


@pytest.mark.django_db
def test_sign_does_not_overwrite_partner_email(client):
    """Заполненный оператором email не перезаписывается адресом из формы подписания."""
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")

    from catalog.models import Partner

    _ensure_templates_and_operator()
    partner = Partner.objects.create(name="Acme Spa", email="operator@acme.test")
    _agreement, raw = PartnerAgreement.issue(partner=partner, email=partner.email)

    response = client.post(
        reverse("agreement-sign", kwargs={"token": raw}),
        data=json.dumps({
            "partner_legal_name": "Acme LLC",
            "partner_tax_id": "405123456",
            "partner_legal_address": "Tbilisi, Example st. 1",
            "email": "signed@acme.test",
            "agreed": True,
            "signature_base64": TINY_PNG_B64,
        }),
        content_type="application/json",
    )
    assert response.status_code == 200, response.content

    partner.refresh_from_db()
    assert partner.email == "operator@acme.test"

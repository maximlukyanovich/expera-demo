from datetime import timedelta
from decimal import Decimal

import pytest
from django.template.loader import render_to_string
from django.utils import timezone

from catalog.models import City, Experience, Partner
from agreements.models import OperatorProfile
from certificates.invoice import (
    _operator_info,
    build_invoice_pdf_context,
    get_invoice_texts,
)
from certificates.models import Certificate


def _experience(*, partner=None, slug="inv-exp"):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug,
        title="Spa day",
        city=city,
        price_gel=Decimal("150.00"),
        is_active=True,
        is_approved=True,
        partner=partner,
    )


def _certificate(experience, **overrides):
    defaults = dict(
        initial_amount_gel=Decimal("150.00"),
        balance_gel=Decimal("150.00"),
        gifted_experience=experience,
        selected_experience=experience,
        valid_from=timezone.now() - timedelta(days=1),
        expires_at=timezone.now() + timedelta(days=200),
        locale="ru",
        buyer_email="buyer@example.com",
    )
    defaults.update(overrides)
    return Certificate.objects.create(**defaults)


@pytest.mark.django_db
def test_invoice_texts_relabel_and_new_keys():
    ru = get_invoice_texts("ru")
    assert "агент" in ru["operator_section"].lower()
    assert ru["seller_section"]
    assert ru["voucher_type_note"]
    assert ru["no_cash_note"]

    en = get_invoice_texts("en")
    assert "agent" in en["operator_section"].lower()
    assert "single-use" in en["voucher_type_note"].lower()


@pytest.mark.django_db
def test_invoice_context_seller_from_snapshot():
    partner = Partner.objects.create(name="Acme Spa", email="p@example.com", legal_name="ИП Иванов")
    exp = _experience(partner=partner)
    cert = _certificate(
        exp, partner_name="Acme Spa", partner_legal_name="ИП Иванов", partner_tax_id="304987654"
    )

    ctx = build_invoice_pdf_context(cert, "ru")

    assert ctx.seller_name == "ИП Иванов"
    assert ctx.seller_tax_id == "304987654"
    assert ctx.voucher_type_note
    assert ctx.no_cash_note


@pytest.mark.django_db
def test_invoice_context_seller_falls_back_to_live_partner():
    # Снапшот пуст (legacy-сертификат) — берём живого партнёра.
    partner = Partner.objects.create(name="Beta Spa", email="p@example.com")
    exp = _experience(partner=partner, slug="inv-exp-live")
    cert = _certificate(exp, partner_name="", partner_legal_name="")

    ctx = build_invoice_pdf_context(cert, "ru")

    assert ctx.seller_name == "Beta Spa"


@pytest.mark.django_db
def test_invoice_context_partnerless_has_empty_seller():
    exp = _experience(partner=None, slug="inv-exp-partnerless")
    cert = _certificate(exp)

    ctx = build_invoice_pdf_context(cert, "ru")

    assert ctx.seller_name == ""


@pytest.mark.django_db
def test_invoice_html_renders_new_blocks():
    partner = Partner.objects.create(name="Acme Spa", email="p@example.com", legal_name="ИП Иванов")
    exp = _experience(partner=partner, slug="inv-exp-html")
    cert = _certificate(exp, partner_name="Acme Spa", partner_legal_name="ИП Иванов")

    ctx = build_invoice_pdf_context(cert, "ru")
    html = render_to_string("certificates/pdf/invoice.html", {"ctx": ctx})

    assert "ИП Иванов" in html  # продавец
    assert ctx.texts["seller_section"] in html
    assert "агент Партнёра" in html  # переименованный получатель платежа
    assert "одноразовый" in html  # voucher-type
    assert "обналичиванию" in html  # no-cash


@pytest.mark.django_db
def test_invoice_html_hides_seller_when_empty():
    exp = _experience(partner=None, slug="inv-exp-html-empty")
    cert = _certificate(exp)

    ctx = build_invoice_pdf_context(cert, "ru")
    html = render_to_string("certificates/pdf/invoice.html", {"ctx": ctx})

    # Блок продавца не рендерится, но no-cash примечание остаётся.
    assert ctx.texts["seller_section"] not in html
    assert "обналичиванию" in html


@pytest.mark.django_db
def test_operator_info_reads_profile_not_env(monkeypatch):
    """Реквизиты оператора берутся из профиля, а не из `LEGAL_*`.

    До объединения источников инвойс читал env, а договор — профиль, и одни и
    те же данные жили в двух местах внутри одного процесса.
    """
    profile = OperatorProfile.get_solo()
    profile.legal_name = "Иван Иванов"
    profile.legal_name_ru = "Иван Иванов"
    profile.legal_name_en = "Ivan Ivanov"
    profile.legal_name_ka = "ივან ივანოვი"
    profile.address = "Тбилиси, улица Тестовая, 1"
    profile.address_ru = "Тбилиси, улица Тестовая, 1"
    profile.address_en = "Tbilisi, Test street, 1"
    profile.tax_id = "123456789"
    profile.save()

    # Значения из окружения больше не должны попадать в инвойс.
    monkeypatch.setenv("LEGAL_ENTITY_NAME_RU", "ИП Из Окружения")
    monkeypatch.setenv("LEGAL_ADDRESS_RU", "Адрес из окружения")
    monkeypatch.setenv("LEGAL_TAX_ID", "000000000")

    ru = _operator_info("ru")
    assert ru["name"] == "ИП Иван Иванов"
    assert ru["address"] == "Тбилиси, улица Тестовая, 1"
    assert ru["tax_id"] == "123456789"

    # Организационно-правовую форму подставляет документ, в профиле — только ФИО.
    assert _operator_info("en")["name"] == "Individual Entrepreneur Ivan Ivanov"
    assert _operator_info("en")["address"] == "Tbilisi, Test street, 1"
    assert _operator_info("ka")["name"].endswith("ივან ივანოვი")

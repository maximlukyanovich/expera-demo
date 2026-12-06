"""Тесты миграции 0038 и новых блоков писем (юр-ревью, волна 3).

Письмо Получателю: уведомление об источнике данных (ст. 25 — данные получены
не от субъекта) с вариантами «есть имя / только email». Письмо Покупателю:
строка об оферте и условия отказа со ссылкой на форму возврата.
Контракт миграции тот же, что у 0033: правим только незаданный админом дефолт,
обратимо.
"""

import importlib
from datetime import timedelta
from decimal import Decimal

import pytest
from django.apps import apps as global_apps
from django.utils import timezone

from catalog.models import City, Experience
from certificates.models import Certificate, EmailTemplate
from certificates.tasks import (
    build_buyer_email_context,
    build_recipient_email_context,
)
from payments.models import Order


@pytest.fixture()
def mig():
    return importlib.import_module(
        "certificates.migrations.0038_email_templates_privacy_and_offer"
    )


def _make_certificate(**overrides) -> Certificate:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience, _ = Experience.objects.get_or_create(
        slug="spa-privacy-email",
        defaults={
            "title": "SPA Privacy Email",
            "city": city,
            "price_gel": Decimal("200.00"),
            "is_active": True,
        },
    )
    params = {
        "initial_amount_gel": experience.price_gel,
        "balance_gel": experience.price_gel,
        "gifted_experience": experience,
        "selected_experience": experience,
        "valid_from": timezone.now() - timedelta(minutes=1),
        "expires_at": timezone.now() + timedelta(days=365),
        "locale": "ru",
        "buyer_email": "buyer@example.com",
        "gifted_experience_title_i18n": {"ru": "SPA", "en": "SPA", "ka": "SPA"},
        "gifted_experience_short_description_i18n": {"ru": "D", "en": "D", "ka": "D"},
        "gifted_experience_cover_image_url": "",
    }
    params.update(overrides)
    return Certificate.objects.create(**params)


# --- Миграция 0038 -----------------------------------------------------------


@pytest.mark.django_db
def test_migration_updates_both_kinds(mig):
    for kind in ("recipient_certificate", "buyer_certificate"):
        EmailTemplate.objects.update_or_create(
            kind=kind,
            locale="ru",
            defaults={"subject": "s", "body": mig.OLD_DEFAULTS[kind]["ru"]},
        )

    mig.forwards(global_apps, None)

    recipient = EmailTemplate.objects.get(kind="recipient_certificate", locale="ru")
    assert "{privacy_notice_block}" in recipient.body
    buyer = EmailTemplate.objects.get(kind="buyer_certificate", locale="ru")
    assert "{offer_terms_line}" in buyer.body
    assert "Право отказа" in buyer.body
    assert "{refund_request_url}" in buyer.body


@pytest.mark.django_db
def test_migration_leaves_admin_edited_template(mig):
    edited = "Полностью переписанное админом письмо.\n"
    EmailTemplate.objects.update_or_create(
        kind="buyer_certificate", locale="ru", defaults={"subject": "s", "body": edited}
    )

    mig.forwards(global_apps, None)

    assert EmailTemplate.objects.get(kind="buyer_certificate", locale="ru").body == edited


@pytest.mark.django_db
def test_migration_is_reversible(mig):
    old = mig.OLD_DEFAULTS["recipient_certificate"]["en"]
    tpl, _ = EmailTemplate.objects.update_or_create(
        kind="recipient_certificate", locale="en", defaults={"subject": "s", "body": old}
    )

    mig.forwards(global_apps, None)
    tpl.refresh_from_db()
    assert "{privacy_notice_block}" in tpl.body

    mig.backwards(global_apps, None)
    tpl.refresh_from_db()
    assert tpl.body == old


# --- Контекст письма Получателю ---------------------------------------------


@pytest.mark.django_db
def test_recipient_context_privacy_notice_with_name():
    certificate = _make_certificate(recipient_name="Nino", recipient_email="n@example.com")

    context = build_recipient_email_context(
        certificate=certificate, locale="ru", url="https://x/ru/certificates/1",
        experience_title="SPA",
    )

    block = context["privacy_notice_block"]
    assert "Ваши имя и email нам передал Покупатель" in block
    assert "/ru/privacy" in block
    # Дарителя называем ролью, не именем: имени Покупателя в данных нет.
    assert "buyer@example.com" not in block


@pytest.mark.django_db
def test_recipient_context_privacy_notice_email_only():
    certificate = _make_certificate(recipient_name="", recipient_email="n@example.com")

    context = build_recipient_email_context(
        certificate=certificate, locale="ru", url="https://x/ru/certificates/1",
        experience_title="SPA",
    )

    assert "Ваш email нам передал Покупатель" in context["privacy_notice_block"]


# --- Контекст письма Покупателю ---------------------------------------------


@pytest.mark.django_db
def test_buyer_context_includes_offer_version_from_order():
    certificate = _make_certificate()
    Order.objects.create(
        experience=certificate.gifted_experience,
        amount_gel=certificate.initial_amount_gel,
        buyer_email="buyer@example.com",
        recipient_email="buyer@example.com",
        valid_from=certificate.valid_from,
        offer_version="2026-08-22",
        certificate=certificate,
    )

    context = build_buyer_email_context(
        certificate=certificate, locale="ru", url="https://x/ru/certificates/1",
    )

    assert "редакция от 2026-08-22" in context["offer_terms_line"]
    assert "/ru/offer" in context["offer_terms_line"]
    assert context["refund_request_url"].endswith("/ru/contacts")


@pytest.mark.django_db
def test_buyer_context_without_order_falls_back_to_plain_offer_line():
    certificate = _make_certificate()

    context = build_buyer_email_context(
        certificate=certificate, locale="ru", url="https://x/ru/certificates/1",
    )

    assert "редакция" not in context["offer_terms_line"]
    assert "/ru/offer" in context["offer_terms_line"]


@pytest.mark.django_db
def test_buyer_context_includes_early_performance_line_when_consented():
    certificate = _make_certificate()
    Order.objects.create(
        experience=certificate.gifted_experience,
        amount_gel=certificate.initial_amount_gel,
        buyer_email="buyer@example.com",
        recipient_email="buyer@example.com",
        valid_from=certificate.valid_from,
        early_performance_consent=True,
        certificate=certificate,
    )

    context = build_buyer_email_context(
        certificate=certificate, locale="ru", url="https://x/ru/certificates/1",
    )

    assert "Вы согласились" in context["early_performance_line"]


@pytest.mark.django_db
def test_buyer_context_early_performance_line_empty_without_consent():
    certificate = _make_certificate()

    context = build_buyer_email_context(
        certificate=certificate, locale="ru", url="https://x/ru/certificates/1",
    )

    assert context["early_performance_line"] == ""

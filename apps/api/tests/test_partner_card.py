"""Тесты карточки партнёра: необязательный email и город как дефолт для соглашения."""
from __future__ import annotations

import pytest

from agreements.models import (
    AgreementLanguage,
    AgreementTemplate,
    OperatorProfile,
    PartnerAgreement,
)
from catalog.models import City, Partner


def _ensure_templates_and_operator() -> None:
    """Минимальный набор шаблонов + профиль оператора для `PartnerAgreement.issue`."""
    if not AgreementTemplate.objects.filter(language=AgreementLanguage.EN, is_active=True).exists():
        AgreementTemplate.objects.create(
            language=AgreementLanguage.EN,
            version=1,
            content="# Test EN\n\nParty: {{ partner_legal_name }}\n",
            is_active=True,
        )
    OperatorProfile.get_solo()


@pytest.fixture
def tbilisi() -> City:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return city


@pytest.fixture
def batumi() -> City:
    city, _ = City.objects.get_or_create(slug="batumi", defaults={"title": "Batumi"})
    return city


@pytest.mark.django_db
def test_partner_email_is_optional():
    """Партнёра можно завести без email — валидация модели проходит."""
    partner = Partner(name="Acme")
    partner.full_clean()
    partner.save()

    assert Partner.objects.get(pk=partner.pk).email == ""


@pytest.mark.django_db
def test_issue_prefills_city_from_partner(tbilisi):
    """Город партнёра подставляется в соглашение как «Город подписания»."""
    _ensure_templates_and_operator()
    partner = Partner.objects.create(name="Acme", city=tbilisi)

    agreement, _raw = PartnerAgreement.issue(partner=partner)

    assert agreement.city_id == tbilisi.id


@pytest.mark.django_db
def test_issue_explicit_city_wins_over_partner_city(tbilisi, batumi):
    """Явно переданный город перебивает дефолт из карточки партнёра."""
    _ensure_templates_and_operator()
    partner = Partner.objects.create(name="Acme", city=tbilisi)

    agreement, _raw = PartnerAgreement.issue(partner=partner, city=batumi)

    assert agreement.city_id == batumi.id


@pytest.mark.django_db
def test_issue_without_partner_city_leaves_agreement_city_empty():
    """Партнёр без города — соглашение выпускается, город остаётся пустым."""
    _ensure_templates_and_operator()
    partner = Partner.objects.create(name="Acme")

    agreement, _raw = PartnerAgreement.issue(partner=partner)

    assert agreement.city_id is None


@pytest.mark.django_db
def test_issue_without_partner_at_all_leaves_city_empty():
    """Соглашение без привязки к партнёру не падает на резолве города."""
    _ensure_templates_and_operator()

    agreement, _raw = PartnerAgreement.issue(partner_legal_name="Acme LLC")

    assert agreement.city_id is None


@pytest.mark.django_db
def test_partner_email_blank_gives_empty_agreement_email(tbilisi):
    """Партнёр без email → в соглашении пустой email, выпуск не падает."""
    _ensure_templates_and_operator()
    partner = Partner.objects.create(name="Acme", city=tbilisi)

    agreement, _raw = PartnerAgreement.issue(partner=partner, email=partner.email)

    assert agreement.email == ""


@pytest.mark.django_db
def test_city_with_partners_cannot_be_deleted(tbilisi):
    """`on_delete=PROTECT`: город, назначенный партнёру, не удаляется молча."""
    from django.db.models import ProtectedError

    Partner.objects.create(name="Acme", city=tbilisi)

    with pytest.raises(ProtectedError):
        tbilisi.delete()

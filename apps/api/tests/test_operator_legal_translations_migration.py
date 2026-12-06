"""Тесты миграции 0034: перенос локализованных реквизитов оператора из env.

Ловушка, ради которой тест и написан: modeltranslation копирует `default`
базового поля в языковые, поэтому сразу после схема-миграции они непустые —
проверка «поле пустое?» такие поля молча пропускала, и перенос не срабатывал.
"""

import importlib

import pytest
from django.apps import apps as global_apps

from agreements.models import OperatorProfile


@pytest.fixture()
def mig():
    return importlib.import_module(
        "agreements.migrations.0034_seed_operator_legal_translations"
    )


def _field_default(name: str) -> str:
    return OperatorProfile._meta.get_field(name).default


def _profile_with_copied_defaults() -> OperatorProfile:
    """Состояние сразу после 0033.

    Django заполняет новые колонки дефолтом поля, а не текущим значением
    базовой колонки, — именно это и делает языковые поля «непустыми».
    """
    profile = OperatorProfile.get_solo()
    profile.legal_name = _field_default("legal_name")
    profile.address = _field_default("address")
    for language in ("ru", "en", "ka"):
        setattr(profile, f"legal_name_{language}", _field_default("legal_name"))
        setattr(profile, f"address_{language}", _field_default("address"))
    profile.save()
    return profile


def _set_env(monkeypatch) -> None:
    monkeypatch.setenv("LEGAL_ENTITY_NAME_RU", "ИП Максим Лукьянович")
    monkeypatch.setenv("LEGAL_ENTITY_NAME_EN", "Individual Entrepreneur Maxim Lukyanovich")
    monkeypatch.setenv("LEGAL_ENTITY_NAME_KA", "ინდივიდუალური მეწარმე მაქსიმ ლუკიანოვიჩ")
    monkeypatch.setenv("LEGAL_ADDRESS_RU", "Грузия, Тбилиси, улица Мурмана Лебанидзе, № 10")
    monkeypatch.setenv("LEGAL_ADDRESS_EN", "Georgia, Tbilisi, Murman Lebanidze street, No. 10")
    monkeypatch.setenv("LEGAL_ADDRESS_KA", "საქართველო, თბილისი, მურმან ლებანიძის ქუჩა, N 10")


@pytest.mark.django_db
def test_forward_overwrites_copied_defaults(mig, monkeypatch):
    profile = _profile_with_copied_defaults()
    _set_env(monkeypatch)

    mig.seed_translations(global_apps, None)

    profile.refresh_from_db()
    # Организационно-правовая форма срезана — её проставляет сам документ.
    assert profile.legal_name_ru == "Максим Лукьянович"
    assert profile.legal_name_en == "Maxim Lukyanovich"
    assert profile.legal_name_ka == "მაქსიმ ლუკიანოვიჩ"
    assert profile.address_en == "Georgia, Tbilisi, Murman Lebanidze street, No. 10"
    assert profile.address_ka.startswith("საქართველო")


@pytest.mark.django_db
def test_forward_keeps_values_edited_by_operator(mig, monkeypatch):
    profile = _profile_with_copied_defaults()
    profile.legal_name_ru = "Отредактировано вручную"
    profile.address_en = "Edited by hand"
    profile.save()
    _set_env(monkeypatch)

    mig.seed_translations(global_apps, None)

    profile.refresh_from_db()
    assert profile.legal_name_ru == "Отредактировано вручную"
    assert profile.address_en == "Edited by hand"


@pytest.mark.django_db
def test_forward_is_idempotent(mig, monkeypatch):
    _profile_with_copied_defaults()
    _set_env(monkeypatch)

    mig.seed_translations(global_apps, None)
    first = OperatorProfile.get_solo()
    snapshot = (first.legal_name_ru, first.legal_name_en, first.address_en)

    mig.seed_translations(global_apps, None)
    second = OperatorProfile.get_solo()
    assert (second.legal_name_ru, second.legal_name_en, second.address_en) == snapshot


@pytest.mark.django_db
def test_forward_without_env_leaves_profile_untouched(mig, monkeypatch):
    profile = _profile_with_copied_defaults()
    for suffix in ("RU", "EN", "KA"):
        monkeypatch.delenv(f"LEGAL_ENTITY_NAME_{suffix}", raising=False)
        monkeypatch.delenv(f"LEGAL_ADDRESS_{suffix}", raising=False)

    mig.seed_translations(global_apps, None)

    profile.refresh_from_db()
    assert profile.legal_name_ru == _field_default("legal_name")
    assert profile.address_en == _field_default("address")

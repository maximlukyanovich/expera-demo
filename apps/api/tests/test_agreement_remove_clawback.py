"""Тесты миграции 0029: убрать clawback из §4 + термины «Покупатель»/«Получатель».

Проверяем контракт «правим только незаданный админом текст»: канон обновляется,
изменённый вручную — нет, миграция обратима, идемпотентна.
"""

import importlib

import pytest
from django.apps import apps as global_apps

from agreements.models import AgreementLanguage, AgreementTemplate


def _mig(name):
    return importlib.import_module(f"agreements.migrations.{name}")


# Базовый §4 из 0018 (3 пункта) — его заменяем на канон 0028, чтобы получить
# текущее состояние БД (0018 + §4 с clawback из 0028).
_BASE_FIN_0018_RU = (
    "## 4. Финансовые условия\n\n"
    "1. Платформа удерживает комиссию **{{ commission_percent }}%** от стоимости услуги.\n"
    "2. Выплата Партнёру производится после подтверждения оказания услуги.\n"
    "3. Выплаты производятся регулярно (например, раз в неделю) за оказанные услуги."
)


@pytest.fixture()
def mig():
    return _mig("0029_agreement_remove_clawback_add_parties")


@pytest.fixture()
def current_ru_content():
    """Актуальное состояние RU-шаблона в БД: 0018 + §4-канон 0028 (с clawback)."""
    ru18 = _mig("0018_reseed_templates_unified_termination").RU_CONTENT
    fin_0028 = _mig("0028_agreement_voucher_agent_clauses")._CLAUSES["ru"]["fin_new"]
    return ru18.replace(_BASE_FIN_0018_RU, fin_0028)


@pytest.mark.django_db
def test_forward_removes_clawback_and_adds_terms(mig, current_ru_content):
    tpl, _ = AgreementTemplate.objects.update_or_create(
        name="default", language=AgreementLanguage.RU, version=1,
        defaults={"content": current_ru_content, "is_active": True},
    )
    # Стартовое состояние действительно содержит clawback.
    assert "удерживать резерв" in tpl.content and "взыскать" in tpl.content

    mig.apply_forward(global_apps, None)

    tpl.refresh_from_db()
    body = tpl.content
    # clawback-формулировки убраны (слово «резерв» остаётся в «резерв не формируется»)
    assert "удерживать резерв" not in body
    assert "взыскать" not in body
    assert "чарджбэки" not in body
    assert "вычитать возвраты" not in body
    # термины введены
    assert "**Покупатель**" in body
    assert "**Получатель**" in body
    # клиент → термины в теле
    assert "Покупатель оплачивает подарочный сертификат" in body
    assert "Получатель не пришёл (no-show)" in body
    # §4 п.4 — новая формулировка без удержаний
    assert "резерв не формируется" in body


@pytest.mark.django_db
def test_reverse_restores_canon(mig, current_ru_content):
    tpl, _ = AgreementTemplate.objects.update_or_create(
        name="default", language=AgreementLanguage.RU, version=1,
        defaults={"content": current_ru_content, "is_active": True},
    )

    mig.apply_forward(global_apps, None)
    mig.apply_reverse(global_apps, None)

    tpl.refresh_from_db()
    assert tpl.content == current_ru_content  # вернулись к исходному 0028-канону


@pytest.mark.django_db
def test_forward_is_idempotent(mig, current_ru_content):
    tpl, _ = AgreementTemplate.objects.update_or_create(
        name="default", language=AgreementLanguage.RU, version=1,
        defaults={"content": current_ru_content, "is_active": True},
    )

    mig.apply_forward(global_apps, None)
    tpl.refresh_from_db()
    after_once = tpl.content

    mig.apply_forward(global_apps, None)
    tpl.refresh_from_db()
    # Повторный прогон ничего не меняет — термины не задваиваются.
    assert tpl.content == after_once
    assert after_once.count("**Покупатель**") == 1


@pytest.mark.django_db
def test_admin_edited_template_untouched(mig):
    edited = "# Свой договор\n\nПолностью переписанный админом текст без известных блоков.\n"
    tpl, _ = AgreementTemplate.objects.update_or_create(
        name="default", language=AgreementLanguage.RU, version=1,
        defaults={"content": edited, "is_active": True},
    )

    mig.apply_forward(global_apps, None)

    tpl.refresh_from_db()
    assert tpl.content == edited  # не тронут — известных фрагментов нет

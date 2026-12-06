"""Тесты миграции 0031: идентификация сторон в §1 (юр. имя, бренд, номер, подписант).

Проверяем тот же контракт, что и у 0027–0029: канон обновляется, изменённый
админом текст — нет, миграция обратима и идемпотентна. Плюс — что итоговый §1
рендерится в осмысленный текст для обоих типов партнёра (ИП и компания).
"""

import importlib

import pytest
from django.apps import apps as global_apps
from django.template import Context, Template

from agreements.models import AgreementLanguage, AgreementTemplate


def _mig(name):
    return importlib.import_module(f"agreements.migrations.{name}")


# Базовый §4 из 0018 (3 пункта) — его заменяем на канон 0028, чтобы затем
# прогнать 0029 и получить состояние БД, на которое ложится 0031.
_BASE_FIN_0018_RU = (
    "## 4. Финансовые условия\n\n"
    "1. Платформа удерживает комиссию **{{ commission_percent }}%** от стоимости услуги.\n"
    "2. Выплата Партнёру производится после подтверждения оказания услуги.\n"
    "3. Выплаты производятся регулярно (например, раз в неделю) за оказанные услуги."
)


@pytest.fixture()
def mig():
    return _mig("0031_agreement_parties_identification")


@pytest.fixture()
def current_ru_content():
    """Актуальное состояние RU-шаблона в БД: 0018 + §4-канон 0028 + правки 0029."""
    ru18 = _mig("0018_reseed_templates_unified_termination").RU_CONTENT
    fin_0028 = _mig("0028_agreement_voucher_agent_clauses")._CLAUSES["ru"]["fin_new"]
    content = ru18.replace(_BASE_FIN_0018_RU, fin_0028)

    clauses_0029 = _mig("0029_agreement_remove_clawback_add_parties")._CLAUSES["ru"]
    for block in ("parties", "subject", "workflow", "fin", "noshow"):
        content = content.replace(clauses_0029[f"{block}_old"], clauses_0029[f"{block}_new"])
    return content


def _seed(content: str) -> AgreementTemplate:
    tpl, _ = AgreementTemplate.objects.update_or_create(
        name="default", language=AgreementLanguage.RU, version=1,
        defaults={"content": content, "is_active": True},
    )
    return tpl


def _render(content: str, **values) -> str:
    ctx = {
        "operator_legal_name": "Maxim Lukyanovich",
        "operator_tax_id": "01001099999",
        "platform_name": "Expera",
        "partner_legal_name": "",
        "partner_tax_id": "",
        "partner_name": "",
        "partner_position": "",
        "company_name": "",
        "commission_percent": "15",
        "term_label": "1 год",
        "notice_period_label": "30 дней",
        "date": "01.01.2026",
    }
    ctx.update(values)
    return Template(content).render(Context(ctx))


@pytest.mark.django_db
def test_forward_adds_identification_placeholders(mig, current_ru_content):
    tpl = _seed(current_ru_content)
    # Стартовое состояние: сторона названа только именем, номеров нет.
    assert "{{ partner_legal_name }}" not in tpl.content
    assert "{{ partner_tax_id }}" not in tpl.content

    mig.apply_forward(global_apps, None)

    tpl.refresh_from_db()
    body = tpl.content
    assert "{{ partner_legal_name }}" in body
    assert "{{ partner_tax_id }}" in body
    assert "{% if operator_tax_id %}" in body
    # Термины Покупатель/Получатель из 0029 на месте — §1 не перезаписан целиком.
    assert "**Покупатель**" in body
    assert "**Получатель**" in body


@pytest.mark.django_db
def test_reverse_restores_canon(mig, current_ru_content):
    tpl = _seed(current_ru_content)

    mig.apply_forward(global_apps, None)
    mig.apply_reverse(global_apps, None)

    tpl.refresh_from_db()
    assert tpl.content == current_ru_content


@pytest.mark.django_db
def test_forward_is_idempotent(mig, current_ru_content):
    tpl = _seed(current_ru_content)

    mig.apply_forward(global_apps, None)
    tpl.refresh_from_db()
    after_once = tpl.content

    mig.apply_forward(global_apps, None)
    tpl.refresh_from_db()
    assert tpl.content == after_once
    assert after_once.count("{{ partner_legal_name }}") == 1


@pytest.mark.django_db
def test_admin_edited_template_untouched(mig):
    edited = "# Свой договор\n\nПолностью переписанный админом текст без известных блоков.\n"
    tpl = _seed(edited)

    mig.apply_forward(global_apps, None)

    tpl.refresh_from_db()
    assert tpl.content == edited


@pytest.mark.django_db
def test_rendered_parties_for_sole_trader(mig, current_ru_content):
    """ИП: подписанта нет — блок «в лице» не выводится, дублирования имени нет."""
    tpl = _seed(current_ru_content)
    mig.apply_forward(global_apps, None)
    tpl.refresh_from_db()

    rendered = _render(
        tpl.content,
        partner_legal_name="ИП Нино Беридзе",
        partner_tax_id="01001012345",
    )
    assert "**ИП Нино Беридзе**, идентификационный номер 01001012345, далее — «Партнёр»," in rendered
    assert "в лице" not in rendered
    assert "идентификационный номер 01001099999 (оператор платформы" in rendered


@pytest.mark.django_db
def test_rendered_parties_for_company_with_representative(mig, current_ru_content):
    """Компания: бренд, номер и подписант с должностью — всё в одной строке §1."""
    tpl = _seed(current_ru_content)
    mig.apply_forward(global_apps, None)
    tpl.refresh_from_db()

    rendered = _render(
        tpl.content,
        partner_legal_name="ООО «Сансет Студио»",
        company_name="Sunset",
        partner_tax_id="405123456",
        partner_name="Нино Беридзе",
        partner_position="Директор",
    )
    assert (
        "**ООО «Сансет Студио»** (бренд «Sunset»), идентификационный номер 405123456, "
        "в лице Нино Беридзе, Директор, далее — «Партнёр»,"
    ) in rendered

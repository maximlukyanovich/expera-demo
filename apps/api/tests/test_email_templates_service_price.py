"""Тесты data-миграции 0032: подпись «Номинал» → «Стоимость услуги» в письме.

Проверяем контракт «правим только незаданный админом дефолт»: строку-канон
обновляем, изменённую вручную — не трогаем, миграция обратима.
"""

import importlib

import pytest
from django.apps import apps as global_apps

from certificates.models import EmailTemplate


@pytest.fixture()
def mig():
    return importlib.import_module(
        "certificates.migrations.0032_email_templates_service_price_label"
    )


@pytest.mark.django_db
def test_migration_updates_untouched_default(mig):
    old = mig.OLD_DEFAULTS["ru"]
    tpl, _ = EmailTemplate.objects.update_or_create(
        kind=mig.KIND, locale="ru",
        defaults={"subject": old["subject"], "body": old["body"]},
    )

    mig.forwards(global_apps, None)

    tpl.refresh_from_db()
    assert "Стоимость услуги: {amount} ₾" in tpl.body
    assert "Номинал:" not in tpl.body


@pytest.mark.django_db
def test_migration_leaves_admin_edited_template(mig):
    edited_body = "Полностью переписанное админом письмо: {amount} ₾\n"
    tpl, _ = EmailTemplate.objects.update_or_create(
        kind=mig.KIND, locale="ru",
        defaults={"subject": "Своя тема", "body": edited_body},
    )

    mig.forwards(global_apps, None)

    tpl.refresh_from_db()
    assert tpl.body == edited_body  # не тронут


@pytest.mark.django_db
def test_migration_is_reversible(mig):
    old = mig.OLD_DEFAULTS["en"]
    tpl, _ = EmailTemplate.objects.update_or_create(
        kind=mig.KIND, locale="en",
        defaults={"subject": old["subject"], "body": old["body"]},
    )

    mig.forwards(global_apps, None)
    tpl.refresh_from_db()
    assert "Service price: {amount} ₾" in tpl.body

    mig.backwards(global_apps, None)
    tpl.refresh_from_db()
    assert "Amount: {amount} ₾" in tpl.body
    assert "Service price:" not in tpl.body

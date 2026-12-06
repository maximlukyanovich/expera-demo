"""Тесты миграции 0033: строка «Действителен до» в письме получателю.

Проверяем контракт «правим только незаданный админом дефолт»: канон обновляется,
изменённый вручную — нет, миграция обратима.
"""

import importlib

import pytest
from django.apps import apps as global_apps

from certificates.models import EmailTemplate


@pytest.fixture()
def mig():
    return importlib.import_module(
        "certificates.migrations.0033_recipient_email_add_expires_at"
    )


@pytest.mark.django_db
def test_migration_adds_expires_at_line(mig):
    old = mig.OLD_DEFAULTS["ru"]
    tpl, _ = EmailTemplate.objects.update_or_create(
        kind=mig.KIND, locale="ru", defaults={"subject": "s", "body": old}
    )

    mig.forwards(global_apps, None)

    tpl.refresh_from_db()
    assert "Действителен до: {expires_at}" in tpl.body
    assert "Действует с: {valid_from}" in tpl.body  # прежняя строка на месте


@pytest.mark.django_db
def test_migration_leaves_admin_edited_template(mig):
    edited = "Полностью переписанное админом письмо без известных строк.\n"
    tpl, _ = EmailTemplate.objects.update_or_create(
        kind=mig.KIND, locale="ru", defaults={"subject": "s", "body": edited}
    )

    mig.forwards(global_apps, None)

    tpl.refresh_from_db()
    assert tpl.body == edited


@pytest.mark.django_db
def test_migration_is_reversible(mig):
    old = mig.OLD_DEFAULTS["en"]
    tpl, _ = EmailTemplate.objects.update_or_create(
        kind=mig.KIND, locale="en", defaults={"subject": "s", "body": old}
    )

    mig.forwards(global_apps, None)
    tpl.refresh_from_db()
    assert "Valid until: {expires_at}" in tpl.body

    mig.backwards(global_apps, None)
    tpl.refresh_from_db()
    assert "Valid until: {expires_at}" not in tpl.body
    assert tpl.body == old

"""Заменяет hashing-схему токена на plain-text.

До: `token_hash` (SHA256+salt+pepper) + `token_salt` — нельзя восстановить raw.
После: `token` (plain `secrets.token_urlsafe(48)`) — оператор видит ссылку
прямо в админке.

Trade-off зафиксирован в `docs/TECHDEBT.md`. После MVP схема вернётся
к hashing с механизмом «безопасного раскрытия» (Redis-кэш / magic link).

Миграция:
1. Добавляет `token` как nullable.
2. Для всех существующих записей генерирует новые случайные токены
   (старые ссылки уже не работают — их хеши никак не восстановить, поэтому
   эквивалент «полного перевыпуска»).
3. Делает `token` NOT NULL + unique.
4. Удаляет `token_hash` и `token_salt`.
"""
from __future__ import annotations

import secrets

from django.db import migrations, models


def fill_tokens(apps, schema_editor):
    PartnerAgreement = apps.get_model("agreements", "PartnerAgreement")
    for instance in PartnerAgreement.objects.all():
        instance.token = secrets.token_urlsafe(48)
        instance.save(update_fields=["token"])


def noop_reverse_fill(apps, schema_editor):
    # Откат заполнения не имеет смысла — новые токены уже выданы.
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("agreements", "0007_operatorprofile_personal_id_operatorprofile_tax_id"),
    ]

    operations = [
        migrations.AddField(
            model_name="partneragreement",
            name="token",
            field=models.CharField(max_length=128, null=True, unique=True, db_index=True),
        ),
        migrations.RunPython(fill_tokens, reverse_code=noop_reverse_fill),
        migrations.AlterField(
            model_name="partneragreement",
            name="token",
            field=models.CharField(max_length=128, unique=True, db_index=True),
        ),
        migrations.RemoveField(
            model_name="partneragreement",
            name="token_hash",
        ),
        migrations.RemoveField(
            model_name="partneragreement",
            name="token_salt",
        ),
    ]

"""Меняет тип `PartnerAgreement.city` с CharField на ForeignKey(catalog.City).

Плоскую конверсию (`AlterField` напрямую) Postgres не позволяет: пустая
строка не парсится в UUID. Поле `city` было добавлено всего пару часов назад
и нигде не использовалось в продакшне (его значение везде пустое), поэтому
безопасно удалить старую колонку и завести новую под тем же именем.

Если у вас локально оказались тестовые записи с непустым `city` строкой —
их значения после миграции не сохранятся; нужно будет выбрать город заново
в админке `PartnerAgreement` (теперь — селектор из `catalog.City`).
"""
from __future__ import annotations

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0031_alter_partner_commission_rate"),
        ("agreements", "0022_remove_date_line_from_templates"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="partneragreement",
            name="city",
        ),
        migrations.AddField(
            model_name="partneragreement",
            name="city",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="catalog.city",
                verbose_name="Город подписания",
                help_text=(
                    "Выбирается из справочника городов. Slug отдаётся фронту, "
                    "там подставляется локализованное имя через "
                    "`catalog.city.<slug>` из `messages/{locale}.json`. "
                    "В PDF используется `City.title` как есть."
                ),
            ),
        ),
    ]

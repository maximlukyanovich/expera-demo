"""Убирает строчку с датой из markdown-шаблонов.

Дата теперь рендерится в шапке HTML-обёртки PDF (вместе с полем `city`
из инстанса соглашения), поэтому дублировать её в самом тексте не нужно.

Применяется только к контенту шаблонов; уже подписанные snapshot-тексты
(`PartnerAgreement.snapshot_content*`) не трогаются — они зафиксированы
на момент подписания и должны оставаться неизменными.
"""
from __future__ import annotations

from django.db import migrations


# Префикс «Date:» меняется по языку. Удаляем строку целиком, вместе с
# завершающим пустым переносом, чтобы не оставалось двойных пустых строк.
_MARKERS = (
    "**Date:** {{ date }}",
    "**Дата:** {{ date }}",
    "**თარიღი:** {{ date }}",
)


def _strip(content: str) -> str:
    new = content
    for marker in _MARKERS:
        new = new.replace(f"{marker}\n\n", "")
        new = new.replace(f"{marker}\n", "")
        new = new.replace(marker, "")
    return new


def remove_date_line(apps, schema_editor):
    AgreementTemplate = apps.get_model("agreements", "AgreementTemplate")
    for tpl in AgreementTemplate.objects.all():
        new_content = _strip(tpl.content)
        if new_content != tpl.content:
            tpl.content = new_content
            tpl.save(update_fields=["content"])


def add_date_line(apps, schema_editor):
    """Reverse: вставляет дату обратно после первого `# ` заголовка."""
    AgreementTemplate = apps.get_model("agreements", "AgreementTemplate")
    marker_by_language = {
        "en": "**Date:** {{ date }}",
        "ru": "**Дата:** {{ date }}",
        "ka": "**თარიღი:** {{ date }}",
    }
    for tpl in AgreementTemplate.objects.all():
        marker = marker_by_language.get(tpl.language)
        if not marker or marker in tpl.content:
            continue
        lines = tpl.content.split("\n")
        for i, line in enumerate(lines):
            if line.startswith("# "):
                # Вставляем после заголовка с пустыми строками-разделителями.
                lines[i + 1:i + 1] = ["", marker, ""]
                break
        tpl.content = "\n".join(lines)
        tpl.save(update_fields=["content"])


class Migration(migrations.Migration):

    dependencies = [
        ("agreements", "0021_partneragreement_city"),
    ]

    operations = [
        migrations.RunPython(remove_date_line, add_date_line),
    ]

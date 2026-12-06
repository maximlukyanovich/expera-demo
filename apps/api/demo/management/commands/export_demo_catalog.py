"""Выгружает каталог демо-стенда в фикстуру demo/fixtures/catalog.json.

Каталог демо настраивают в админке (локально или на стенде): услуги, партнёры,
опции, фото в Cloudinary. Эта команда фиксирует результат в репозитории, а
seed_demo на пустой базе загружает его вместо сид-каталога — так стенд
поднимается с тем же каталогом, что был настроен.

Фото в фикстуре — пути файлов в хранилище (Cloudinary), сами файлы не копируются:
стенд должен смотреть в тот же аккаунт Cloudinary.

Отзывы посетителей (привязанные к активациям сертификатов) не выгружаются: они
ссылаются на сертификаты, которых в фикстуре нет, и всё равно сбрасываются ночью.
"""

from __future__ import annotations

import json
from io import StringIO
from pathlib import Path

import tempfile

from django.apps import apps
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

CATALOG_FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "catalog.json"

# Справочники, которые на чистой базе уже создают миграции и сиды таксономии — со
# своими UUID. Строки фикстуры с тем же слагом должны лечь на существующие записи.
SLUG_MATCHED_MODELS = ("catalog.city", "catalog.category", "catalog.subcategory", "catalog.tag")


def load_demo_catalog(path: Path = CATALOG_FIXTURE) -> None:
    """Загружает фикстуру каталога, сопоставив справочники с существующими по слагу.

    loaddata вставляет строки с первичными ключами из фикстуры, а города (и прочие
    справочники) на свежей базе уже есть с другими UUID — вставка упала бы на
    уникальном слаге. Поэтому ключи таких строк подменяются на существующие, а
    вместе с ними — все ссылки на них в остальных строках (FK и M2M).
    """
    rows = json.loads(path.read_text(encoding="utf-8"))
    remap: dict[str, str] = {}
    for row in rows:
        if row["model"] not in SLUG_MATCHED_MODELS:
            continue
        model = apps.get_model(row["model"])
        existing = model.objects.filter(slug=row["fields"]["slug"]).values_list("pk", flat=True).first()
        if existing is not None and str(existing) != row["pk"]:
            remap[row["pk"]] = str(existing)

    def swap(value):
        if isinstance(value, list):
            return [swap(item) for item in value]
        return remap.get(value, value) if isinstance(value, str) else value

    for row in rows:
        row["pk"] = swap(row["pk"])
        row["fields"] = {name: swap(value) for name, value in row["fields"].items()}

    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as handle:
        json.dump(rows, handle, ensure_ascii=False)
    try:
        call_command("loaddata", handle.name)
    finally:
        Path(handle.name).unlink(missing_ok=True)


class Command(BaseCommand):
    help = "Выгружает каталог (catalog.*) в demo/fixtures/catalog.json"

    def add_arguments(self, parser):
        parser.add_argument("--output", default=str(CATALOG_FIXTURE), help="Куда записать фикстуру")

    def handle(self, *args, **options):
        if not getattr(settings, "DEMO_MODE", False):
            raise CommandError("export_demo_catalog — часть демо-стенда, запускается только при DEMO_MODE=1")

        buffer = StringIO()
        call_command("dumpdata", "catalog", stdout=buffer)
        rows = json.loads(buffer.getvalue())
        rows = [
            row for row in rows
            if not (row["model"] == "catalog.review" and row["fields"].get("activation"))
        ]

        output = Path(options["output"])
        output.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

        counts: dict[str, int] = {}
        for row in rows:
            counts[row["model"]] = counts.get(row["model"], 0) + 1
        self.stdout.write(self.style.SUCCESS(f"Каталог выгружен: {output}"))
        for model, count in sorted(counts.items()):
            self.stdout.write(f"  {model}: {count}")

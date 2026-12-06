"""Фото демо-каталога: загружает demo/fixtures/catalog/<slug>-<n>.webp в галереи услуг.

Фото — CC0 / Public Domain (источники в fixtures/catalog/CREDITS.md). Файлы
уходят в настроенное хранилище (на демо-стенде — Cloudinary) через обычный
FileField, как при загрузке из админки.

Услуги, у которых галерея уже есть, команда не трогает: фото правят в админке,
и повторный запуск (или seed_demo на пустом каталоге) их не перезапишет.
"""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError

from catalog.models import Experience, ExperienceMedia, MediaType

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures" / "catalog"
FILE_NAME = re.compile(r"^(?P<slug>.+)-(?P<order>\d+)\.webp$")


class Command(BaseCommand):
    help = "Загружает фото демо-каталога в галереи услуг без фото"

    def handle(self, *args, **options):
        if not getattr(settings, "DEMO_MODE", False):
            raise CommandError("seed_demo_media — часть демо-стенда, запускается только при DEMO_MODE=1")

        files_by_slug: dict[str, list[tuple[int, Path]]] = defaultdict(list)
        for path in sorted(FIXTURES_DIR.glob("*.webp")):
            match = FILE_NAME.match(path.name)
            if match:
                files_by_slug[match["slug"]].append((int(match["order"]), path))

        added = 0
        for slug, files in files_by_slug.items():
            experience = Experience.objects.filter(slug=slug).first()
            if experience is None:
                self.stdout.write(f"  нет услуги {slug} — пропуск")
                continue
            if experience.media.exists():
                continue
            # seed_catalog ставит в устаревшее cover_image_url случайную картинку picsum,
            # а она приоритетнее галереи — снимаем, чтобы обложкой стало первое фото.
            if experience.cover_image_url:
                experience.cover_image_url = ""
                experience.save(update_fields=["cover_image_url"])
            for order, path in sorted(files):
                with path.open("rb") as handle:
                    ExperienceMedia.objects.create(
                        experience=experience,
                        media_type=MediaType.PHOTO,
                        file=File(handle, name=path.name),
                        order=order,
                    )
                added += 1

        self.stdout.write(self.style.SUCCESS(f"Фото демо-каталога: загружено {added}"))

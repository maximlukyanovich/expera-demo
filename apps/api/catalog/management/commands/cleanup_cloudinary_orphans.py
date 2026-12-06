"""Удаляет из Cloudinary файлы, на которые нет ссылок в БД (orphans).

Безопасность многослойная:
- whitelist префиксов «можно трогать» (никогда не лезем в certificates/);
- по умолчанию --dry-run, удаление только при явном --execute;
- --min-age-days N (по умолчанию 7) — не трогаем свежие ассеты, чтобы не
  попасть в гонку с активной загрузкой;
- работаем только в рамках текущего CLOUDINARY_FOLDER (на проде не зацепим
  staging-папку и наоборот).

Bulk-операции (queryset.update / queryset.delete) сигналы не зовут — отсюда
накапливающийся мусор. Эта команда — backstop поверх сигналов.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Iterable

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


# Папки, которые команда МОЖЕТ удалять (относительно CLOUDINARY_FOLDER).
ALLOWED_PREFIXES: tuple[str, ...] = (
    "experiences/",
    "partners/",
    "reviews/",
    "operator/",
    "agreements/",
)

# Папки, которые команда НИКОГДА не трогает (даже если попадают под allowed).
# Здесь живут юридически значимые/исторические документы — храним как audit
# trail, чистим только вручную через Cloudinary UI.
DENIED_PREFIXES: tuple[str, ...] = (
    "certificates/",          # email-вложения сертификатов — не управляются ORM
    "agreements/signed/",     # подписанные PDF договоров с партнёрами
    "partners/agreements/",   # legacy ручные договоры на Partner.agreement_file
)


class Command(BaseCommand):
    help = "Находит orphan-файлы в Cloudinary под текущим CLOUDINARY_FOLDER и удаляет их."

    def add_arguments(self, parser):
        parser.add_argument(
            "--execute",
            action="store_true",
            help="Удалить файлы. Без флага — только показывает план (dry-run).",
        )
        parser.add_argument(
            "--min-age-days",
            type=int,
            default=7,
            help="Не трогать файлы моложе N дней (по умолчанию 7).",
        )
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Без интерактивного подтверждения при --execute.",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=0,
            help="Удалить не более N файлов за прогон (0 = без лимита).",
        )

    def handle(self, *args, **opts):
        execute: bool = opts["execute"]
        min_age_days: int = opts["min_age_days"]
        confirmed: bool = opts["yes"]
        limit: int = opts["limit"]

        try:
            import cloudinary
            import cloudinary.api
            import cloudinary.uploader
        except ImportError as exc:
            raise CommandError(f"cloudinary SDK недоступен: {exc}") from exc

        prefix = (
            getattr(settings, "CLOUDINARY_STORAGE", {}).get("PREFIX")
            or ""
        ).strip().rstrip("/")
        if not prefix:
            raise CommandError(
                "CLOUDINARY_FOLDER пустой — отказываюсь работать в корне Cloudinary."
            )
        prefix_with_slash = f"{prefix}/"

        self.stdout.write(f"CLOUDINARY_FOLDER: {prefix}")
        self.stdout.write(f"min_age_days:      {min_age_days}")
        self.stdout.write(f"mode:              {'EXECUTE' if execute else 'DRY-RUN'}")
        self.stdout.write("")

        # 1. Перечень всех ассетов в нашей папке (image / raw / video).
        cloud_assets: list[dict] = []
        for rtype in ("image", "raw", "video"):
            for asset in self._iter_resources(rtype, prefix_with_slash):
                cloud_assets.append({
                    "public_id": asset["public_id"],
                    "resource_type": rtype,
                    "created_at": asset.get("created_at"),
                })
        self.stdout.write(f"Всего файлов в Cloudinary под {prefix}/: {len(cloud_assets)}")

        # 2. Whitelist + denylist + age cutoff.
        cutoff = datetime.now(tz=timezone.utc) - timedelta(days=min_age_days)
        eligible: list[dict] = []
        for a in cloud_assets:
            rel = a["public_id"][len(prefix_with_slash):]
            if any(rel.startswith(d) for d in DENIED_PREFIXES):
                continue
            if not any(rel.startswith(p) for p in ALLOWED_PREFIXES):
                continue
            created_iso = a.get("created_at")
            if created_iso:
                try:
                    created = datetime.fromisoformat(created_iso.replace("Z", "+00:00"))
                except ValueError:
                    created = None
                if created and created > cutoff:
                    continue
            eligible.append(a)
        self.stdout.write(
            f"Прошли whitelist + age cutoff:   {len(eligible)}"
        )

        # 3. Что реально используется в БД.
        referenced = self._collect_referenced_paths(prefix_with_slash)
        self.stdout.write(f"Ссылаются записи БД (после нормализации): {len(referenced)}")

        # 4. Orphans = eligible \ referenced.
        orphans = [a for a in eligible if a["public_id"] not in referenced]
        self.stdout.write(self.style.WARNING(f"Orphans к удалению: {len(orphans)}"))
        self.stdout.write("")

        if not orphans:
            self.stdout.write(self.style.SUCCESS("Чисто, удалять нечего."))
            return

        # Превью (первые 50).
        self.stdout.write("Первые 50:")
        for a in orphans[:50]:
            self.stdout.write(f"  [{a['resource_type']}] {a['public_id']}")
        if len(orphans) > 50:
            self.stdout.write(f"  ... и ещё {len(orphans) - 50}")
        self.stdout.write("")

        if not execute:
            self.stdout.write(self.style.NOTICE(
                "DRY-RUN: ничего не удалено. Запусти с --execute, чтобы удалить."
            ))
            return

        # 5. Подтверждение.
        if not confirmed:
            answer = input(f"Удалить {len(orphans)} файлов? [yes/no]: ").strip().lower()
            if answer != "yes":
                self.stdout.write("Отменено.")
                return

        # 6. Удаление.
        if limit and limit > 0:
            orphans = orphans[:limit]

        deleted = failed = 0
        for a in orphans:
            try:
                cloudinary.uploader.destroy(
                    a["public_id"],
                    resource_type=a["resource_type"],
                    invalidate=True,
                )
                deleted += 1
            except Exception as exc:
                self.stderr.write(
                    f"FAIL [{a['resource_type']}] {a['public_id']}: {exc}"
                )
                failed += 1

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Удалено: {deleted}"))
        if failed:
            self.stdout.write(self.style.ERROR(f"Не удалось: {failed}"))

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _iter_resources(self, resource_type: str, prefix: str) -> Iterable[dict]:
        """Пагинированный list по типу ресурса."""
        import cloudinary.api

        cursor = None
        while True:
            kw = {
                "type": "upload",
                "prefix": prefix,
                "max_results": 500,
                "resource_type": resource_type,
            }
            if cursor:
                kw["next_cursor"] = cursor
            try:
                res = cloudinary.api.resources(**kw)
            except Exception as exc:
                self.stderr.write(
                    f"warning: list {resource_type} failed: {exc}"
                )
                return
            for r in res.get("resources", []):
                yield r
            cursor = res.get("next_cursor")
            if not cursor:
                return

    def _collect_referenced_paths(self, prefix_with_slash: str) -> set[str]:
        """Собирает public_id всех файлов, на которые ссылается БД.

        Нормализует путь: storage хранит относительный path, сюда мы кладём
        FULL public_id (с CLOUDINARY_FOLDER префиксом), чтобы сравнивать
        с тем, что приходит из Cloudinary API.
        """
        from agreements.models import OperatorProfile, PartnerAgreement
        from catalog.models import Experience, ExperienceMedia, Partner, Review

        sources = (
            (Experience, "cover_image"),
            (ExperienceMedia, "file"),
            (Partner, "agreement_file"),
            (Review, "photo"),
            (OperatorProfile, "signature"),
            (PartnerAgreement, "signature_image"),
            (PartnerAgreement, "signed_pdf"),
        )

        result: set[str] = set()
        for model, field in sources:
            qs = model.objects.exclude(**{f"{field}__exact": ""})
            for raw in qs.values_list(field, flat=True):
                if not raw:
                    continue
                value = str(raw).strip()
                if not value:
                    continue
                # Нормализация: если путь уже с нашим префиксом — оставляем
                # как есть; если нет — добавляем (например, после bulk-rewrite
                # пути могут быть без префикса).
                if value.startswith(prefix_with_slash):
                    result.add(value)
                else:
                    result.add(prefix_with_slash + value)
        return result

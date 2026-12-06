"""Синхронизирует каталог из JSON-дампа staging в текущую БД.

Политики:
- Tag: upsert по slug (перезаписываем поля).
- Partner: skip, если id (UUID) уже есть; иначе создаём с тем же id.
  У Partner нет slug — используем UUID как natural key.
- Experience: skip, если slug уже есть; иначе создаём с FK-резолвом по slug.
- ExperienceTag: get_or_create для каждой пары (experience_slug, tag_slug),
  если оба объекта присутствуют на проде.
- ExperienceOption / ExperienceMedia: создаём только для свежесозданных
  Experience. Для уже существующих (skipped) не трогаем — они «ровно те же».
- City / Category / Subcategory: только для резолва FK, ничего не пишем.

Ссылки на файлы в Cloudinary (ExperienceMedia.file) сохраняются из дампа
как есть — для перенесённых данных они останутся в папке staging.

Использование:

    python manage.py sync_catalog_from_staging --input /app/dump.json [--dry-run]

Входной JSON — вывод `manage.py dumpdata` со списком моделей:

    catalog.City catalog.Category catalog.Subcategory
    catalog.Partner catalog.Tag catalog.Experience
    catalog.ExperienceTag catalog.ExperienceOption catalog.ExperienceMedia
"""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.models import (
    Category,
    City,
    Experience,
    ExperienceMedia,
    ExperienceOption,
    ExperienceTag,
    Partner,
    Subcategory,
    Tag,
)


Row = dict[str, Any]
Stats = dict[str, int]


class Command(BaseCommand):
    help = (
        "Переносит Partner / Tag / Experience / связки / Option / Media "
        "из JSON-дампа staging. Tag обновляет по slug, остальное — skip-if-slug-exists."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--input",
            required=True,
            help="Путь к JSON-файлу (вывод manage.py dumpdata).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Прогнать в транзакции с rollback — показать статистику, не менять БД.",
        )

    def handle(self, *args, **opts):
        path = opts["input"]
        dry_run = opts["dry_run"]

        try:
            with open(path, encoding="utf-8") as fh:
                rows: list[Row] = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            raise CommandError(f"Не удалось прочитать {path}: {exc}") from exc

        by_model: dict[str, list[Row]] = defaultdict(list)
        for row in rows:
            by_model[row["model"]].append(row)

        with transaction.atomic():
            prod_slug = self._prod_slug_maps()

            tag_stats = self._sync_tags(by_model.get("catalog.tag", []))
            # Обновляем lookup тегов: могли появиться новые.
            prod_slug["tag"] = {t.slug: str(t.pk) for t in Tag.objects.all()}

            partner_stats = self._sync_partners(by_model.get("catalog.partner", []))

            exp_stats, created_exp_sids = self._sync_experiences(
                by_model.get("catalog.experience", []),
                by_model,
                prod_slug,
            )

            link_stats = self._sync_experience_tags(
                by_model.get("catalog.experiencetag", []),
                by_model,
            )

            opt_stats = self._sync_options(
                by_model.get("catalog.experienceoption", []),
                created_exp_sids,
            )
            media_stats = self._sync_media(
                by_model.get("catalog.experiencemedia", []),
                created_exp_sids,
            )

            if dry_run:
                self.stdout.write(self.style.WARNING("DRY RUN — откатываем транзакцию"))
                transaction.set_rollback(True)

        self._report("Tag", tag_stats)
        self._report("Partner", partner_stats)
        self._report("Experience", exp_stats)
        self._report("ExperienceTag", link_stats)
        self._report("ExperienceOption", opt_stats)
        self._report("ExperienceMedia", media_stats)

    # ------------------------------------------------------------------
    # Lookups
    # ------------------------------------------------------------------

    def _prod_slug_maps(self) -> dict[str, dict[str, str]]:
        """slug → prod_pk (как строка) для всех справочников на проде.

        Partner здесь не учитывается: у него нет slug, FK резолвится по UUID.
        """
        return {
            "city": {c.slug: str(c.pk) for c in City.objects.all()},
            "category": {c.slug: str(c.pk) for c in Category.objects.all()},
            "subcategory": {s.slug: str(s.pk) for s in Subcategory.objects.all()},
            "tag": {t.slug: str(t.pk) for t in Tag.objects.all()},
        }

    def _stage_slug_map(self, model_name: str, by_model: dict) -> dict[str, str]:
        """staging_pk → slug по дампу."""
        return {
            str(r["pk"]): r["fields"]["slug"]
            for r in by_model.get(model_name, [])
            if r["fields"].get("slug")
        }

    # ------------------------------------------------------------------
    # Tag
    # ------------------------------------------------------------------

    def _sync_tags(self, rows: list[Row]) -> Stats:
        created = updated = 0
        for row in rows:
            fields = dict(row["fields"])
            slug = fields.pop("slug")
            _, was_created = Tag.objects.update_or_create(slug=slug, defaults=fields)
            if was_created:
                created += 1
            else:
                updated += 1
        return {"created": created, "updated": updated, "skipped": 0}

    # ------------------------------------------------------------------
    # Partner
    # ------------------------------------------------------------------

    def _sync_partners(self, rows: list[Row]) -> Stats:
        created = skipped = 0
        existing_ids = set(str(pk) for pk in Partner.objects.values_list("pk", flat=True))
        for row in rows:
            fields = dict(row["fields"])
            if str(row["pk"]) in existing_ids:
                skipped += 1
                continue
            Partner.objects.create(pk=row["pk"], **fields)
            created += 1
        return {"created": created, "updated": 0, "skipped": skipped}

    # ------------------------------------------------------------------
    # Experience
    # ------------------------------------------------------------------

    def _sync_experiences(
        self,
        rows: list[Row],
        by_model: dict,
        prod_slug: dict[str, dict[str, str]],
    ) -> tuple[Stats, set[str]]:
        stage_city = self._stage_slug_map("catalog.city", by_model)
        stage_cat = self._stage_slug_map("catalog.category", by_model)
        stage_sub = self._stage_slug_map("catalog.subcategory", by_model)
        prod_partner_ids = set(str(pk) for pk in Partner.objects.values_list("pk", flat=True))

        created = skipped = 0
        created_sids: set[str] = set()
        existing_slugs = set(Experience.objects.values_list("slug", flat=True))

        for row in rows:
            fields = dict(row["fields"])
            slug = fields["slug"]
            if slug in existing_slugs:
                skipped += 1
                continue

            # FK: city (обязательный).
            city_sid = str(fields.pop("city"))
            city_slug = stage_city.get(city_sid)
            city_pk = prod_slug["city"].get(city_slug) if city_slug else None
            if not city_pk:
                self.stdout.write(
                    self.style.ERROR(
                        f"Experience {slug}: city не найден на проде "
                        f"(staging={city_sid}, slug={city_slug}) — пропускаю"
                    )
                )
                skipped += 1
                continue
            fields["city_id"] = city_pk

            # FK: primary_category (nullable).
            pc_sid = fields.pop("primary_category", None)
            if pc_sid:
                pc_slug = stage_cat.get(str(pc_sid))
                fields["primary_category_id"] = (
                    prod_slug["category"].get(pc_slug) if pc_slug else None
                )
            else:
                fields["primary_category_id"] = None

            # FK: partner (nullable). Partner идентифицируется по UUID,
            # а на проде он создан с тем же UUID, что в дампе.
            p_sid = fields.pop("partner", None)
            if p_sid and str(p_sid) in prod_partner_ids:
                fields["partner_id"] = str(p_sid)
            else:
                fields["partner_id"] = None

            # M2M: subcategories — применим после create().
            sub_sids = fields.pop("subcategories", []) or []

            # M2M: tags идёт через ExperienceTag, не должен быть прямым полем.
            fields.pop("tags", None)

            exp = Experience.objects.create(pk=row["pk"], **fields)

            sub_prod_ids = [
                prod_slug["subcategory"][stage_sub[str(sid)]]
                for sid in sub_sids
                if str(sid) in stage_sub and stage_sub[str(sid)] in prod_slug["subcategory"]
            ]
            if sub_prod_ids:
                exp.subcategories.set(sub_prod_ids)

            created_sids.add(str(row["pk"]))
            created += 1

        return {"created": created, "updated": 0, "skipped": skipped}, created_sids

    # ------------------------------------------------------------------
    # ExperienceTag
    # ------------------------------------------------------------------

    def _sync_experience_tags(self, rows: list[Row], by_model: dict) -> Stats:
        stage_exp = self._stage_slug_map("catalog.experience", by_model)
        stage_tag = self._stage_slug_map("catalog.tag", by_model)
        prod_exp = {e.slug: str(e.pk) for e in Experience.objects.all()}
        prod_tag = {t.slug: str(t.pk) for t in Tag.objects.all()}

        created = skipped = 0
        for row in rows:
            f = row["fields"]
            exp_slug = stage_exp.get(str(f["experience"]))
            tag_slug = stage_tag.get(str(f["tag"]))
            exp_pk = prod_exp.get(exp_slug) if exp_slug else None
            tag_pk = prod_tag.get(tag_slug) if tag_slug else None
            if not exp_pk or not tag_pk:
                skipped += 1
                continue
            _, was_created = ExperienceTag.objects.get_or_create(
                experience_id=exp_pk,
                tag_id=tag_pk,
            )
            if was_created:
                created += 1
            else:
                skipped += 1
        return {"created": created, "updated": 0, "skipped": skipped}

    # ------------------------------------------------------------------
    # ExperienceOption / ExperienceMedia
    # ------------------------------------------------------------------

    def _sync_options(self, rows: list[Row], created_exp_sids: set[str]) -> Stats:
        return self._create_for_new_experiences(rows, created_exp_sids, ExperienceOption)

    def _sync_media(self, rows: list[Row], created_exp_sids: set[str]) -> Stats:
        return self._create_for_new_experiences(rows, created_exp_sids, ExperienceMedia)

    def _create_for_new_experiences(
        self,
        rows: list[Row],
        created_exp_sids: set[str],
        model,
    ) -> Stats:
        created = skipped = 0
        for row in rows:
            fields = dict(row["fields"])
            exp_sid = str(fields.pop("experience"))
            if exp_sid not in created_exp_sids:
                skipped += 1
                continue
            # Новое Experience создавалось с staging-pk → используем тот же UUID.
            fields["experience_id"] = exp_sid
            model.objects.create(pk=row["pk"], **fields)
            created += 1
        return {"created": created, "updated": 0, "skipped": skipped}

    # ------------------------------------------------------------------
    # Отчёт
    # ------------------------------------------------------------------

    def _report(self, name: str, stats: Stats) -> None:
        self.stdout.write(
            f"{name}: created={stats['created']} "
            f"updated={stats['updated']} skipped={stats['skipped']}"
        )

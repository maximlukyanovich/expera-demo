from django.db import migrations, models


def backfill_selected_snapshots(apps, schema_editor):
    Certificate = apps.get_model("certificates", "Certificate")
    ExperienceOption = apps.get_model("catalog", "ExperienceOption")

    qs = (
        Certificate.objects
        .select_related("gifted_experience", "selected_experience")
        .only(
            "id",
            "gifted_experience_id",
            "selected_experience_id",
            "selected_experience_option_id",
            "gifted_experience_title_i18n",
            "gifted_experience_short_description_i18n",
            "gifted_experience_cover_image_url",
            "gifted_experience_person_count",
            "selected_experience_title_i18n",
            "selected_experience_short_description_i18n",
            "selected_experience_cover_image_url",
            "selected_experience_person_count",
        )
    )

    option_person_count_by_id: dict[str, int] = {}

    for certificate in qs.iterator():
        update_fields: list[str] = []

        # Если selected нет — нечего заполнять.
        if certificate.selected_experience_id is None:
            continue

        selected_title_i18n = getattr(certificate, "selected_experience_title_i18n", None) or {}
        selected_desc_i18n = getattr(certificate, "selected_experience_short_description_i18n", None) or {}
        selected_cover = (getattr(certificate, "selected_experience_cover_image_url", "") or "").strip()

        has_any_selected_snapshot = bool(selected_title_i18n) or bool(selected_desc_i18n) or bool(selected_cover)

        if not has_any_selected_snapshot:
            selected_experience = getattr(certificate, "selected_experience", None)

            if selected_experience is not None:
                certificate.selected_experience_title_i18n = {
                    "ru": getattr(selected_experience, "title_ru", "") or selected_experience.title,
                    "en": getattr(selected_experience, "title_en", "") or selected_experience.title,
                    "ka": getattr(selected_experience, "title_ka", "") or selected_experience.title,
                }
                certificate.selected_experience_short_description_i18n = {
                    "ru": getattr(selected_experience, "short_description_ru", "")
                    or selected_experience.short_description
                    or "",
                    "en": getattr(selected_experience, "short_description_en", "")
                    or selected_experience.short_description
                    or "",
                    "ka": getattr(selected_experience, "short_description_ka", "")
                    or selected_experience.short_description
                    or "",
                }
                certificate.selected_experience_cover_image_url = (selected_experience.cover_image_url or "").strip()
            else:
                certificate.selected_experience_title_i18n = getattr(certificate, "gifted_experience_title_i18n", None) or {}
                certificate.selected_experience_short_description_i18n = (
                    getattr(certificate, "gifted_experience_short_description_i18n", None) or {}
                )
                certificate.selected_experience_cover_image_url = (
                    getattr(certificate, "gifted_experience_cover_image_url", "") or ""
                ).strip()

            update_fields.extend(
                [
                    "selected_experience_title_i18n",
                    "selected_experience_short_description_i18n",
                    "selected_experience_cover_image_url",
                ]
            )

        # person_count: сначала из option, иначе из gifted snapshot (если это та же услуга), иначе 1.
        option_id = getattr(certificate, "selected_experience_option_id", None)
        person_count: int | None = None
        if option_id is not None:
            option_id_str = str(option_id)
            if option_id_str in option_person_count_by_id:
                person_count = option_person_count_by_id[option_id_str]
            else:
                option = ExperienceOption.objects.filter(id=option_id).only("person_count").first()
                if option is not None and getattr(option, "person_count", None):
                    person_count = int(option.person_count)
                option_person_count_by_id[option_id_str] = int(person_count or 0)

        if not person_count:
            if certificate.selected_experience_id == certificate.gifted_experience_id:
                gifted_count = getattr(certificate, "gifted_experience_person_count", None)
                if gifted_count:
                    person_count = int(gifted_count)

        if not person_count:
            person_count = 1

        if int(getattr(certificate, "selected_experience_person_count", 1) or 1) != int(person_count):
            certificate.selected_experience_person_count = int(person_count)
            update_fields.append("selected_experience_person_count")

        if update_fields:
            certificate.save(update_fields=update_fields)


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0013_certificate_gifted_experience_person_count"),
    ]

    operations = [
        migrations.AddField(
            model_name="certificate",
            name="selected_experience_cover_image_url",
            field=models.URLField(blank=True),
        ),
        migrations.AddField(
            model_name="certificate",
            name="selected_experience_person_count",
            field=models.PositiveSmallIntegerField(default=1),
        ),
        migrations.AddField(
            model_name="certificate",
            name="selected_experience_short_description_i18n",
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AddField(
            model_name="certificate",
            name="selected_experience_title_i18n",
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.RunPython(backfill_selected_snapshots, migrations.RunPython.noop),
    ]

from django.db import migrations


def migrate_location_data(apps, schema_editor):
    """Переносит данные из location_approximate в activity_area там, где activity_area пусто."""
    Experience = apps.get_model("catalog", "Experience")
    for exp in Experience.objects.all():
        changed = False
        # Base field
        approx_base = (exp.location_approximate or "").strip()
        area_base = (exp.activity_area or "").strip()
        if approx_base and not area_base:
            exp.activity_area = exp.location_approximate
            changed = True
        # Языковые варианты
        for lang in ("ru", "en", "ka"):
            approx = (getattr(exp, f"location_approximate_{lang}", "") or "").strip()
            area_field = f"activity_area_{lang}"
            area = (getattr(exp, area_field, "") or "").strip()
            if approx and not area:
                setattr(exp, area_field, getattr(exp, f"location_approximate_{lang}"))
                changed = True
        if changed:
            exp.save(
                update_fields=[
                    "activity_area",
                    "activity_area_ru",
                    "activity_area_en",
                    "activity_area_ka",
                ]
            )


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0019_experience_cover_image"),
    ]

    operations = [
        migrations.RunPython(migrate_location_data, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="experience",
            name="location_approximate",
        ),
        migrations.RemoveField(
            model_name="experience",
            name="location_approximate_ru",
        ),
        migrations.RemoveField(
            model_name="experience",
            name="location_approximate_en",
        ),
        migrations.RemoveField(
            model_name="experience",
            name="location_approximate_ka",
        ),
    ]

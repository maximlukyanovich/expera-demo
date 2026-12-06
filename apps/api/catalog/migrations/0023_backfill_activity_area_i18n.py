from django.db import migrations


def backfill_activity_area_i18n(apps, schema_editor):
    """
    Копирует значение base-колонки activity_area в языковые варианты (_ru/_en/_ka)
    там где они NULL. Нужно чтобы modeltranslation-прокси возвращал корректное
    значение при валидации в admin, а не пустую строку после сохранения формы.
    """
    Experience = apps.get_model("catalog", "Experience")
    for exp in Experience.objects.all():
        changed = False
        for lang in ("ru", "en", "ka"):
            field = f"activity_area_{lang}"
            if getattr(exp, field) is None and exp.activity_area:
                setattr(exp, field, exp.activity_area)
                changed = True
        if changed:
            exp.save(update_fields=[f"activity_area_{l}" for l in ("ru", "en", "ka")])


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0022_alter_location_field_options"),
    ]

    operations = [
        migrations.RunPython(
            backfill_activity_area_i18n,
            reverse_code=migrations.RunPython.noop,
        ),
    ]

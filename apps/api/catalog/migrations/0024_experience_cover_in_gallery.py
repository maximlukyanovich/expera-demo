from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0023_backfill_activity_area_i18n"),
    ]

    operations = [
        migrations.AddField(
            model_name="experience",
            name="cover_in_gallery",
            field=models.BooleanField(
                default=True,
                verbose_name="Обложка в галерее",
            ),
        ),
    ]

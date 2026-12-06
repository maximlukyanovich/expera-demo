from django.db import migrations, models


class Migration(migrations.Migration):
    """Меняет location_description и его i18n-варианты с TextField на CharField(500)."""

    dependencies = [
        ("catalog", "0020_remove_location_approximate"),
    ]

    operations = [
        migrations.AlterField(
            model_name="experience",
            name="location_description",
            field=models.CharField(
                verbose_name="Описание места проведения",
                max_length=500,
                blank=True,
            ),
        ),
        migrations.AlterField(
            model_name="experience",
            name="location_description_ru",
            field=models.CharField(max_length=500, null=True, blank=True),
        ),
        migrations.AlterField(
            model_name="experience",
            name="location_description_en",
            field=models.CharField(max_length=500, null=True, blank=True),
        ),
        migrations.AlterField(
            model_name="experience",
            name="location_description_ka",
            field=models.CharField(max_length=500, null=True, blank=True),
        ),
    ]

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0012_remove_experience_categories"),
    ]

    operations = [
        migrations.AddField(
            model_name="experience",
            name="available_months",
            field=models.JSONField(blank=True, default=list, verbose_name="Доступные месяцы"),
        ),
        migrations.DeleteModel(
            name="AvailabilityPeriod",
        ),
    ]

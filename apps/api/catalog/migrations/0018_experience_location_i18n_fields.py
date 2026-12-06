from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0017_experience_meeting_point_address_i18n"),
    ]

    operations = [
        migrations.AddField(
            model_name="experience",
            name="activity_area_en",
            field=models.CharField(max_length=200, null=True, blank=True),
        ),
        migrations.AddField(
            model_name="experience",
            name="activity_area_ka",
            field=models.CharField(max_length=200, null=True, blank=True),
        ),
        migrations.AddField(
            model_name="experience",
            name="activity_area_ru",
            field=models.CharField(max_length=200, null=True, blank=True),
        ),
        migrations.AddField(
            model_name="experience",
            name="location_approximate_en",
            field=models.CharField(max_length=200, null=True, blank=True),
        ),
        migrations.AddField(
            model_name="experience",
            name="location_approximate_ka",
            field=models.CharField(max_length=200, null=True, blank=True),
        ),
        migrations.AddField(
            model_name="experience",
            name="location_approximate_ru",
            field=models.CharField(max_length=200, null=True, blank=True),
        ),
        migrations.AddField(
            model_name="experience",
            name="meeting_point_en",
            field=models.CharField(max_length=200, null=True, blank=True),
        ),
        migrations.AddField(
            model_name="experience",
            name="meeting_point_ka",
            field=models.CharField(max_length=200, null=True, blank=True),
        ),
        migrations.AddField(
            model_name="experience",
            name="meeting_point_ru",
            field=models.CharField(max_length=200, null=True, blank=True),
        ),
    ]

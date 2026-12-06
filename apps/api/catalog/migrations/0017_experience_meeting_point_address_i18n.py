from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0016_review_reviewer_email"),
    ]

    operations = [
        migrations.AddField(
            model_name="experience",
            name="meeting_point_address_en",
            field=models.CharField(max_length=255, null=True, blank=True),
        ),
        migrations.AddField(
            model_name="experience",
            name="meeting_point_address_ka",
            field=models.CharField(max_length=255, null=True, blank=True),
        ),
        migrations.AddField(
            model_name="experience",
            name="meeting_point_address_ru",
            field=models.CharField(max_length=255, null=True, blank=True),
        ),
    ]

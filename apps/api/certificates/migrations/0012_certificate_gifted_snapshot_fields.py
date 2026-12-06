from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0011_certificate_locale"),
    ]

    operations = [
        migrations.AddField(
            model_name="certificate",
            name="gifted_experience_title_i18n",
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AddField(
            model_name="certificate",
            name="gifted_experience_short_description_i18n",
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AddField(
            model_name="certificate",
            name="gifted_experience_cover_image_url",
            field=models.URLField(blank=True),
        ),
    ]

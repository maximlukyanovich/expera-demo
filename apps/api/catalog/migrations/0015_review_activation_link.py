from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0002_selected_experience_option"),
        ("catalog", "0014_tags_and_icons"),
    ]

    operations = [
        migrations.AddField(
            model_name="review",
            name="activation",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="review",
                to="certificates.certificateactivation",
                verbose_name="Активация сертификата",
            ),
        ),
    ]

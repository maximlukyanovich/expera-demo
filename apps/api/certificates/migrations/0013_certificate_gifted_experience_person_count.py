from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0012_certificate_gifted_snapshot_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="certificate",
            name="gifted_experience_person_count",
            field=models.PositiveSmallIntegerField(default=1),
        ),
    ]

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0009_certificate_valid_from_datetime"),
    ]

    operations = [
        migrations.AddField(
            model_name="certificate",
            name="recipient_email_sent_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="certificate",
            name="buyer_email_sent_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]

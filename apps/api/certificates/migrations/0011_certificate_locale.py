from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0010_certificate_email_sent_at"),
    ]

    operations = [
        migrations.AddField(
            model_name="certificate",
            name="locale",
            field=models.CharField(
                choices=[("ru", "Русский"), ("en", "English"), ("ka", "ქართული")],
                db_index=True,
                default="ru",
                max_length=2,
            ),
        ),
    ]

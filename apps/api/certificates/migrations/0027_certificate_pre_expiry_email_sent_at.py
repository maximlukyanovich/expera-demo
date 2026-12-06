from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0026_alter_emailtemplate_kind"),
    ]

    operations = [
        migrations.AddField(
            model_name="certificate",
            name="pre_expiry_email_sent_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0005_certificateactivation_booking_date"),
    ]

    operations = [
        migrations.AddField(
            model_name="certificate",
            name="buyer_email",
            field=models.EmailField(blank=True, max_length=254, verbose_name="Email покупателя"),
        ),
        migrations.AddField(
            model_name="certificate",
            name="recipient_email",
            field=models.EmailField(blank=True, max_length=254, verbose_name="Email получателя"),
        ),
    ]

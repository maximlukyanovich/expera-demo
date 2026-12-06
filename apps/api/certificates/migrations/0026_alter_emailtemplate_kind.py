from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0025_certificateactivation_booking_reschedule_count_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="emailtemplate",
            name="kind",
            field=models.CharField(
                choices=[
                    ("recipient_certificate", "Получателю сертификата"),
                    ("buyer_certificate", "Покупателю сертификата"),
                    ("partner_agreement_signed", "Партнёру: подписанный договор"),
                    ("pre_expiry_certificate", "Получателю: сертификат скоро истекает"),
                ],
                max_length=64,
            ),
        ),
    ]

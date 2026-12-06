# Антифрод/AML: хеш IP покупателя + индексы для velocity-лимитов (email/IP) на /payments/start/.
# Только изменения модели Order. (Пред-существующий дрейф уникального constraint на Payment
# сюда осознанно НЕ включён — это отдельный техдолг, см. docs/TECHDEBT.md.)
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("payments", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="ip_hash",
            field=models.CharField(blank=True, default="", max_length=64),
        ),
        migrations.AddIndex(
            model_name="order",
            index=models.Index(fields=["buyer_email", "created_at"], name="order_email_created_idx"),
        ),
        migrations.AddIndex(
            model_name="order",
            index=models.Index(fields=["ip_hash", "created_at"], name="order_iphash_created_idx"),
        ),
    ]

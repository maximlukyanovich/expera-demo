"""Фиксация принятой версии оферты на заказе (FU4).

Доказательство того, какую редакцию оферты (по дате публикации) принял
покупатель и когда. Версия — серверная константа `LEGAL_OFFER_VERSION`,
момент акцепта — оформление заказа на checkout.
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("payments", "0003_refund_and_refunded_statuses"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="offer_version",
            field=models.CharField(blank=True, default="", max_length=32),
        ),
        migrations.AddField(
            model_name="order",
            name="offer_accepted_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]

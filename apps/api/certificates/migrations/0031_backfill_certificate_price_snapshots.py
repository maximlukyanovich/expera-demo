from django.db import migrations
from django.db.models import F


def backfill_price_snapshots(apps, schema_editor):
    """Проставляет зафиксированную цену услуги для существующих сертификатов.

    Для строк без снапшота берём номинал (`initial_amount_gel`) — консервативный
    «пол»: в общем случае selected == gifted == номинал, и это значение никогда
    не заблокирует активацию существующего сертификата. Идемпотентно (только NULL).
    """
    Certificate = apps.get_model("certificates", "Certificate")
    Certificate.objects.filter(gifted_experience_price_gel__isnull=True).update(
        gifted_experience_price_gel=F("initial_amount_gel"),
    )
    Certificate.objects.filter(selected_experience_price_gel__isnull=True).update(
        selected_experience_price_gel=F("initial_amount_gel"),
    )


def reverse_backfill(apps, schema_editor):
    Certificate = apps.get_model("certificates", "Certificate")
    Certificate.objects.update(
        gifted_experience_price_gel=None,
        selected_experience_price_gel=None,
    )


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0030_certificate_gifted_experience_price_gel_and_more"),
    ]

    operations = [
        migrations.RunPython(backfill_price_snapshots, reverse_backfill),
    ]

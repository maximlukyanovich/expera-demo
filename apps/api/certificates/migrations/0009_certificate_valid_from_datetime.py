import calendar
from datetime import datetime, time

from django.db import migrations, models
from django.utils import timezone


def add_months(value, months: int):
    month_index = (value.month - 1) + months
    year = value.year + (month_index // 12)
    month = (month_index % 12) + 1
    last_day = calendar.monthrange(year, month)[1]
    day = min(value.day, last_day)
    return value.replace(year=year, month=month, day=day)


def compute_expires_at(valid_from: datetime) -> datetime:
    expires_date = add_months(valid_from.date(), 12)
    expires_time = time(
        hour=valid_from.hour,
        minute=valid_from.minute,
        second=valid_from.second,
    )
    naive = datetime.combine(expires_date, expires_time)
    tz = valid_from.tzinfo or timezone.get_current_timezone()
    return timezone.make_aware(naive, timezone=tz)


def forward_recompute_expires_at(apps, schema_editor):
    Certificate = apps.get_model("certificates", "Certificate")

    for certificate in Certificate.objects.all().only("id", "created_at", "valid_from", "expires_at"):
        valid_from = certificate.valid_from
        if valid_from is None:
            valid_from = certificate.created_at
            certificate.valid_from = valid_from
        certificate.expires_at = compute_expires_at(valid_from)
        certificate.save(update_fields=["valid_from", "expires_at"])


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0008_certificate_valid_from"),
    ]

    operations = [
        migrations.AlterField(
            model_name="certificate",
            name="valid_from",
            field=models.DateTimeField(default=timezone.now),
        ),
        migrations.RunPython(forward_recompute_expires_at, migrations.RunPython.noop),
    ]

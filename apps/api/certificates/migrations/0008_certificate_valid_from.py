import calendar
from datetime import date, datetime, time

from django.db import migrations, models
from django.utils import timezone


def add_months(value: date, months: int) -> date:
    month_index = (value.month - 1) + months
    year = value.year + (month_index // 12)
    month = (month_index % 12) + 1
    last_day = calendar.monthrange(year, month)[1]
    day = min(value.day, last_day)
    return date(year, month, day)


def compute_expires_at(valid_from: date) -> datetime:
    expires_date = add_months(valid_from, 12)
    naive = datetime.combine(expires_date, time.min)
    return timezone.make_aware(naive)


def forward_fill_valid_from(apps, schema_editor):
    Certificate = apps.get_model("certificates", "Certificate")

    for certificate in Certificate.objects.all().only("id", "created_at", "valid_from", "expires_at"):
        if certificate.valid_from is None:
            certificate.valid_from = timezone.localdate(certificate.created_at)
        certificate.expires_at = compute_expires_at(certificate.valid_from)
        certificate.save(update_fields=["valid_from", "expires_at"])


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0007_certificateactivation_partner_payout_notes_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="certificate",
            name="valid_from",
            field=models.DateField(blank=True, null=True),
        ),
        migrations.RunPython(forward_fill_valid_from, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="certificate",
            name="valid_from",
            field=models.DateField(default=timezone.localdate),
        ),
    ]

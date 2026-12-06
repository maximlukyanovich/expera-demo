import secrets

from django.db import migrations, models


def backfill_short_code(apps, schema_editor):
    Certificate = apps.get_model("certificates", "Certificate")

    used_codes: set[str] = set(
        Certificate.objects.exclude(short_code__isnull=True)
        .exclude(short_code__exact="")
        .values_list("short_code", flat=True)
    )

    def _new_code() -> str:
        for _ in range(100):
            candidate = f"EX-{secrets.randbelow(900_000) + 100_000}"
            if candidate not in used_codes:
                used_codes.add(candidate)
                return candidate
        raise RuntimeError("Cannot generate unique short_code during backfill")

    for certificate in Certificate.objects.filter(
        models.Q(short_code__isnull=True) | models.Q(short_code__exact="")
    ).iterator():
        certificate.short_code = _new_code()
        certificate.save(update_fields=["short_code"])


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0014_certificate_selected_snapshot_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="certificate",
            name="short_code",
            field=models.CharField(
                max_length=16,
                null=True,
                blank=True,
                editable=False,
            ),
        ),
        migrations.RunPython(backfill_short_code, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="certificate",
            name="short_code",
            field=models.CharField(
                max_length=16,
                unique=True,
                editable=False,
                db_index=True,
            ),
        ),
    ]

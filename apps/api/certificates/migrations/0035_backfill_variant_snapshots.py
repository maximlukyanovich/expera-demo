from django.db import migrations


def _snapshot(option) -> dict:
    """Локальная копия catalog.utils.experience_option_variant_snapshot.

    Миграция не должна зависеть от текущего кода приложения: тот со временем
    меняется, а миграция обязана давать один и тот же результат.
    """
    snapshot = {
        "person_count": option.person_count,
        "duration_minutes": option.duration_minutes,
        "price_gel": str(option.price_gel),
    }

    if option.group_value_id:
        group_value = option.group_value
        group = group_value.group
        snapshot["group"] = {
            "kind": group.kind,
            "slug": group.slug,
            "title_i18n": {
                "ru": group.title_ru or "",
                "en": group.title_en or "",
                "ka": group.title_ka or "",
            },
        }
        fallback = group_value.title or ""
        snapshot["value"] = {
            "slug": group_value.slug,
            "title_i18n": {
                "ru": group_value.title_ru or fallback,
                "en": group_value.title_en or fallback,
                "ka": group_value.title_ka or fallback,
            },
        }

    return snapshot


def backfill_variant_snapshots(apps, schema_editor):
    """Заполняет снапшот комбинации из живой опции там, где он пуст.

    До этой миграции у сертификатов зафиксировано только количество человек, и
    оно уже лежит в `*_person_count`. Остальные оси берём из FK — на момент
    накатки они ещё не менялись, так что снимок точен. Идемпотентно.
    """
    Certificate = apps.get_model("certificates", "Certificate")

    queryset = (
        Certificate.objects
        .filter(selected_experience_option__isnull=False)
        .select_related("selected_experience_option__group_value__group")
        .only("id", "selected_experience_option", "selected_experience_variant_snapshot",
              "gifted_experience_variant_snapshot")
    )

    for certificate in queryset.iterator():
        if certificate.selected_experience_variant_snapshot and certificate.gifted_experience_variant_snapshot:
            continue

        snapshot = _snapshot(certificate.selected_experience_option)
        fields = []
        if not certificate.selected_experience_variant_snapshot:
            certificate.selected_experience_variant_snapshot = snapshot
            fields.append("selected_experience_variant_snapshot")
        if not certificate.gifted_experience_variant_snapshot:
            certificate.gifted_experience_variant_snapshot = snapshot
            fields.append("gifted_experience_variant_snapshot")

        certificate.save(update_fields=fields)


def reverse_backfill(apps, schema_editor):
    Certificate = apps.get_model("certificates", "Certificate")
    Certificate.objects.update(
        gifted_experience_variant_snapshot={},
        selected_experience_variant_snapshot={},
    )


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0034_certificate_variant_snapshots"),
    ]

    operations = [
        migrations.RunPython(backfill_variant_snapshots, reverse_backfill),
    ]

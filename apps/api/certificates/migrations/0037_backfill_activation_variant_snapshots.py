from django.db import migrations


def _snapshot_from_option(option) -> dict:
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


def backfill_activation_snapshots(apps, schema_editor):
    """Заполняет снапшот комбинации на уже выпущенных активациях.

    Приоритет — снапшот сертификата: он описывает проданное. Он подходит, только
    пока сертификат всё ещё держит ту же комбинацию, что и активация; после
    активации `selected_experience_option` обнуляется, поэтому для прошлых
    активаций почти всегда сработает фолбэк на живую опцию. На момент накатки
    она ещё не переименована, так что снимок точен. Идемпотентно.
    """
    CertificateActivation = apps.get_model("certificates", "CertificateActivation")

    queryset = (
        CertificateActivation.objects
        .filter(experience_option__isnull=False)
        .select_related("certificate", "experience_option__group_value__group")
    )

    for activation in queryset.iterator():
        if activation.variant_snapshot:
            continue

        certificate = activation.certificate
        same_option = (
            certificate.selected_experience_option_id == activation.experience_option_id
        )
        snapshot = (
            certificate.selected_experience_variant_snapshot
            if same_option and certificate.selected_experience_variant_snapshot
            else _snapshot_from_option(activation.experience_option)
        )

        activation.variant_snapshot = snapshot
        activation.save(update_fields=["variant_snapshot"])


def reverse_backfill(apps, schema_editor):
    CertificateActivation = apps.get_model("certificates", "CertificateActivation")
    CertificateActivation.objects.update(variant_snapshot={})


class Migration(migrations.Migration):

    dependencies = [
        ("certificates", "0036_activation_variant_snapshot"),
    ]

    operations = [
        migrations.RunPython(backfill_activation_snapshots, reverse_backfill),
    ]

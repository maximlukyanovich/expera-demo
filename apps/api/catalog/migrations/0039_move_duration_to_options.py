from django.db import migrations
from django.db.models import Min


def move_duration_to_options(apps, schema_editor):
    """Раскладывает продолжительность услуги по всем её комбинациям.

    Сегодня продолжительность у услуги одна на всех, поэтому копия во все строки —
    точный перенос, а не догадка. Идемпотентно: заполняем только пустые.
    """
    Experience = apps.get_model("catalog", "Experience")
    ExperienceOption = apps.get_model("catalog", "ExperienceOption")

    orphaned = []

    queryset = Experience.objects.filter(duration_minutes__isnull=False).only(
        "id", "slug", "duration_minutes"
    )
    for experience in queryset.iterator():
        updated = ExperienceOption.objects.filter(
            experience_id=experience.id,
            duration_minutes__isnull=True,
        ).update(duration_minutes=experience.duration_minutes)

        if not updated and not ExperienceOption.objects.filter(experience_id=experience.id).exists():
            orphaned.append(experience.slug)

    if orphaned:
        # Переносить некуда: у услуги нет ни одной комбинации. Значение будет потеряно
        # вместе с колонкой в 0040 — поэтому сообщаем громко, а не молча.
        print(
            "\n  ВНИМАНИЕ: продолжительность потеряна у услуг без комбинаций: "
            + ", ".join(sorted(orphaned))
        )


def restore_duration_to_experience(apps, schema_editor):
    """Возвращает продолжительность на услугу — минимумом по её комбинациям.

    Продолжительность у комбинаций при этом НЕ обнуляем: если после миграции завели
    настоящую вариативность, обнуление стёрло бы её. Повторный прогон вперёд такие
    строки просто не тронет.
    """
    Experience = apps.get_model("catalog", "Experience")

    queryset = (
        Experience.objects.filter(options__duration_minutes__isnull=False)
        .annotate(restored=Min("options__duration_minutes"))
        .only("id", "duration_minutes")
    )
    for experience in queryset.iterator():
        experience.duration_minutes = experience.restored
        experience.save(update_fields=["duration_minutes"])


class Migration(migrations.Migration):
    """Продолжительность переезжает с услуги на комбинацию.

    Разбито на две миграции намеренно: RunPython и RemoveField в одном файле
    усложняют откат. Схему снимает 0040.
    """

    dependencies = [
        ("catalog", "0038_experience_option_variant_axes"),
    ]

    operations = [
        migrations.RunPython(move_duration_to_options, restore_duration_to_experience),
    ]

"""Заполняет форму «где» у городов, которые уже есть в каталоге.

Формы заданы списком, а не собраны правилом: в русском часть топонимов
склоняется, а в грузинском послеложная форма для части названий строится не
по схеме «отбросить окончание и добавить -ში» (ბათუმი → ბათუმში, но не всегда).
Города, которых здесь нет, оператор заполняет в админке руками.

Идемпотентно: трогаем только незаполненные поля, чтобы повторный прогон и
накатка на прод поверх ручных правок ничего не затёрли.
"""

from django.db import migrations


# Готовые фразы целиком, включая предлог. Порядок ключей — ru/en/ka.
LOCATIVES = {
    "tbilisi": {
        "ru": "в Тбилиси",
        "en": "in Tbilisi",
        "ka": "თბილისში",
    },
    "batumi": {
        "ru": "в Батуми",
        "en": "in Batumi",
        "ka": "ბათუმში",
    },
}


def seed_locatives(apps, schema_editor):
    City = apps.get_model("catalog", "City")

    def field_default(name: str) -> str:
        # modeltranslation копирует в языковые поля дефолт базового, а не пустую
        # строку, поэтому «незаполненность» проверяем сравнением с дефолтом.
        default = City._meta.get_field(name).default
        return (default or "").strip() if isinstance(default, str) else ""

    base_default = field_default("title_locative")

    for city in City.objects.filter(slug__in=LOCATIVES):
        forms = LOCATIVES[city.slug]
        updated: list[str] = []

        for language, phrase in forms.items():
            field = f"title_locative_{language}"
            current = (getattr(city, field, "") or "").strip()
            if not current or current == field_default(field):
                setattr(city, field, phrase)
                updated.append(field)

        # Базовое поле modeltranslation держит синхронным с языком по умолчанию.
        base = (city.title_locative or "").strip()
        if not base or base == base_default:
            city.title_locative = forms["ru"]
            updated.append("title_locative")

        if updated:
            city.save(update_fields=updated)


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0047_city_title_locative_city_title_locative_en_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_locatives, migrations.RunPython.noop),
    ]

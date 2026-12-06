"""Переносит локализованные имя и адрес оператора из env в профиль.

`LEGAL_ENTITY_NAME_{RU,EN,KA}` и `LEGAL_ADDRESS_{RU,EN,KA}` читал только
генератор инвойса, а договор брал те же реквизиты из `OperatorProfile` — одни
и те же данные жили в двух местах внутри одного процесса. Профиль становится
единственным источником для документов, поэтому переносим значения сюда.

Имя в env хранится в полной форме («ИП Максим Лукьянович»), а в профиле — как
ФИО: организационно-правовая форма подставляется самим документом (в §1
договора она литерал, в инвойсе — локализованная подпись). Поэтому известный
префикс срезаем; если он не найден, оставляем строку как есть.

Идемпотентно: заполняем только пустые поля. Обратной операции нет — данные
остаются в профиле (`RunPython.noop`).
"""

import os

from django.db import migrations


# Организационно-правовая форма в начале строки — она проставляется документом.
_ENTITY_FORM_PREFIXES = {
    "ru": ("ИП ", "Индивидуальный предприниматель "),
    "en": ("Individual Entrepreneur ", "Individual entrepreneur ", "IE "),
    "ka": ("ინდივიდუალური მეწარმე ",),
}


def _strip_entity_form(value: str, language: str) -> str:
    for prefix in _ENTITY_FORM_PREFIXES.get(language, ()):
        if value.startswith(prefix):
            return value[len(prefix):].strip()
    return value


def _needs_seed(profile, field: str, language: str, default: str) -> bool:
    """Перевод считается незаполненным, пока он пуст или равен дефолту поля.

    modeltranslation копирует `default` базового поля в языковые, поэтому сразу
    после схема-миграции они непустые: `legal_name_*` = «Maxim Lukyanovich»,
    `address_*` = русский адрес. Проверка «пусто?» такие поля пропускала.

    Сравниваем именно с дефолтом, а не с текущим базовым полем: modeltranslation
    держит базовое поле синхронным с активным языком, поэтому правка оператора
    на этом языке выглядела бы как нетронутая копия — и мы бы её затёрли.
    """
    current = (getattr(profile, f"{field}_{language}", "") or "").strip()
    return not current or current == default


def seed_translations(apps, schema_editor):
    OperatorProfile = apps.get_model("agreements", "OperatorProfile")
    profile = OperatorProfile.objects.first()
    if profile is None:
        return

    def field_default(name: str) -> str:
        return (OperatorProfile._meta.get_field(name).default or "").strip()

    name_default = field_default("legal_name")
    address_default = field_default("address")

    updated: list[str] = []
    for language in ("ru", "en", "ka"):
        suffix = language.upper()

        name_field = f"legal_name_{language}"
        raw_name = (os.getenv(f"LEGAL_ENTITY_NAME_{suffix}") or "").strip()
        if raw_name and _needs_seed(profile, "legal_name", language, name_default):
            setattr(profile, name_field, _strip_entity_form(raw_name, language))
            updated.append(name_field)

        address_field = f"address_{language}"
        raw_address = (os.getenv(f"LEGAL_ADDRESS_{suffix}") or "").strip()
        if raw_address and _needs_seed(profile, "address", language, address_default):
            setattr(profile, address_field, raw_address)
            updated.append(address_field)

    if updated:
        profile.save(update_fields=updated)


class Migration(migrations.Migration):

    dependencies = [
        ("agreements", "0033_operatorprofile_address_en_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_translations, migrations.RunPython.noop),
    ]

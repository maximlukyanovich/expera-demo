"""Заполняет идентификационный номер оператора из `LEGAL_TAX_ID`.

Номер уже задан в окружении — им пользуются инвойс (`certificates.invoice`) и
футер сайта. С этой миграции он нужен ещё и в §1 договора, поэтому переносим
значение в `OperatorProfile.tax_id`, чтобы оператору не пришлось вводить его
вручную на каждом окружении.

Идемпотентно: заполняем только пустое поле, уже введённое значение не трогаем.
Обратной операции нет — очищать номер при откате незачем (`RunPython.noop`).
"""

import os

from django.db import migrations


def seed_tax_id(apps, schema_editor):
    tax_id = (os.getenv("LEGAL_TAX_ID") or "").strip()
    if not tax_id:
        return

    OperatorProfile = apps.get_model("agreements", "OperatorProfile")
    OperatorProfile.objects.filter(tax_id="").update(tax_id=tax_id)


class Migration(migrations.Migration):

    dependencies = [
        ("agreements", "0031_agreement_parties_identification"),
    ]

    operations = [
        migrations.RunPython(seed_tax_id, migrations.RunPython.noop),
    ]

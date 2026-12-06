"""Однозначная идентификация сторон в разделе «Стороны».

До этой миграции §1 называл стороны только по имени, а «имя партнёра» одновременно
играло роль стороны договора и подписанта. Теперь раздел различает три сущности и
добавляет идентификационные номера обеих сторон:

- **сторона** — `{{ partner_legal_name }}` (юридическое наименование компании или
  ФИО индивидуального предпринимателя), обязательное поле формы подписания;
- **бренд** — `{{ company_name }}`, опциональный, выводится как «бренд «…»»;
- **подписант** — `{{ partner_name }}` и `{{ partner_position }}`, заполняются, только
  если договор подписывает представитель компании; у ИП поле пустое и блок
  «в лице …» не выводится.

Идентификационные номера: `{{ partner_tax_id }}` у партнёра и `{{ operator_tax_id }}`
у платформы. Оба под `{% if %}` — старые черновики и тестовые фикстуры без номера
продолжают рендериться.

Правки таргетированные и идемпотентные: применяются, только если текущий блок найден
целиком (админ-правки не затираются). Обратимо. `version` не бампим.
KA — вычитка носителем отдельно (реестр L9).
"""

from django.db import migrations


# Блоки правок per язык. Каждый (old → new) — независимый идемпотентный replace.
# `old` не является подстрокой `new`: строка Платформы меняется в обоих случаях.
_CLAUSES = {
    "en": {
        "parties_old": (
            "Individual entrepreneur **{{ operator_legal_name }}** (operating the "
            "**{{ platform_name }}** platform), hereinafter — the \"Platform\",\n\n"
            "and\n\n"
            "**{{ partner_name }}**{% if company_name %} ({{ company_name }}){% endif %}, "
            "hereinafter — the \"Partner\","
        ),
        "parties_new": (
            "Individual entrepreneur **{{ operator_legal_name }}**"
            "{% if operator_tax_id %}, identification number {{ operator_tax_id }}{% endif %} "
            "(operating the **{{ platform_name }}** platform), hereinafter — the \"Platform\",\n\n"
            "and\n\n"
            "**{{ partner_legal_name }}**"
            "{% if company_name %} (brand \"{{ company_name }}\"){% endif %}"
            "{% if partner_tax_id %}, identification number {{ partner_tax_id }}{% endif %}"
            "{% if partner_name %}, represented by {{ partner_name }}"
            "{% if partner_position %}, {{ partner_position }}{% endif %}{% endif %}, "
            "hereinafter — the \"Partner\","
        ),
    },
    "ru": {
        "parties_old": (
            "Индивидуальный предприниматель **{{ operator_legal_name }}** "
            "(оператор платформы **{{ platform_name }}**), далее — «Платформа»,\n\n"
            "и\n\n"
            "**{{ partner_name }}**{% if company_name %} ({{ company_name }}){% endif %}, "
            "далее — «Партнёр»,"
        ),
        "parties_new": (
            "Индивидуальный предприниматель **{{ operator_legal_name }}**"
            "{% if operator_tax_id %}, идентификационный номер {{ operator_tax_id }}{% endif %} "
            "(оператор платформы **{{ platform_name }}**), далее — «Платформа»,\n\n"
            "и\n\n"
            "**{{ partner_legal_name }}**"
            "{% if company_name %} (бренд «{{ company_name }}»){% endif %}"
            "{% if partner_tax_id %}, идентификационный номер {{ partner_tax_id }}{% endif %}"
            "{% if partner_name %}, в лице {{ partner_name }}"
            "{% if partner_position %}, {{ partner_position }}{% endif %}{% endif %}, "
            "далее — «Партнёр»,"
        ),
    },
    "ka": {
        "parties_old": (
            "ინდივიდუალური მეწარმე **{{ operator_legal_name }}** "
            "(პლატფორმა **{{ platform_name }}**-ის ოპერატორი), შემდგომში — „პლატფორმა“,\n\n"
            "და\n\n"
            "**{{ partner_name }}**{% if company_name %} ({{ company_name }}){% endif %}, "
            "შემდგომში — „პარტნიორი“,"
        ),
        "parties_new": (
            "ინდივიდუალური მეწარმე **{{ operator_legal_name }}**"
            "{% if operator_tax_id %}, საიდენტიფიკაციო ნომერი {{ operator_tax_id }}{% endif %} "
            "(პლატფორმა **{{ platform_name }}**-ის ოპერატორი), შემდგომში — „პლატფორმა“,\n\n"
            "და\n\n"
            "**{{ partner_legal_name }}**"
            "{% if company_name %} (ბრენდი „{{ company_name }}“){% endif %}"
            "{% if partner_tax_id %}, საიდენტიფიკაციო ნომერი {{ partner_tax_id }}{% endif %}"
            "{% if partner_name %}, წარმომადგენელი: {{ partner_name }}"
            "{% if partner_position %}, {{ partner_position }}{% endif %}{% endif %}, "
            "შემდგომში — „პარტნიორი“,"
        ),
    },
}

_BLOCKS = ("parties",)


def _rewrite(apps, forward: bool):
    AgreementTemplate = apps.get_model("agreements", "AgreementTemplate")
    for lang, repl in _CLAUSES.items():
        for block in _BLOCKS:
            old, new = repl[f"{block}_old"], repl[f"{block}_new"]
            src, dst = (old, new) if forward else (new, old)
            for tpl in AgreementTemplate.objects.filter(language=lang):
                content = tpl.content or ""
                if src in content:
                    tpl.content = content.replace(src, dst)
                    tpl.save(update_fields=["content"])


def apply_forward(apps, schema_editor):
    _rewrite(apps, forward=True)


def apply_reverse(apps, schema_editor):
    _rewrite(apps, forward=False)


class Migration(migrations.Migration):

    dependencies = [
        ("agreements", "0030_partneragreement_partner_legal_name_and_more"),
    ]

    operations = [
        migrations.RunPython(apply_forward, apply_reverse),
    ]

"""Приводит грузинские перекрёстные ссылки к «თავი», как в остальном тексте.

В грузинской версии договора разделы назывались двумя разными словами:

- §4 п.4 (унаследованное): «(no-show, **მე-5 თავი**)» — глава 5;
- §3 п.5 и §4 п.3 (мои, миграции 0036 и 0038): «(**ნაწილი 4**, პუნქტი 5)».

По Гражданскому кодексу Грузии иерархия структурных единиц такая:
`თავი` (глава) → `მუხლი` (статья) → `ნაწილი` (часть внутри статьи) →
`პუნქტი` (подпункт). То есть «ნაწილი 4» означало не «раздел 4», а «часть 4»
уровнем ниже — уровни оказались перепутаны. Грузинская оферта ссылается на
разделы через `თავი` («მე-7 თავით»), и §4 п.4 договора тоже.

Приводим к общему виду: «მე-4 თავის მე-5 პუნქტი» — пункт 5 главы 4,
с порядковыми числительными, как принято в грузинских юридических текстах.

Русская и английская версии не затронуты: там «раздел 4, пункт 5» и
«section 4, clause 5» согласованы сами с собой.

Правки таргетированные и идемпотентные, обратимые. `version` не бампим.
Оставшиеся вопросы по грузинскому — в реестре L9.
"""

from django.db import migrations


_CLAUSES = {
    "ka": {
        "workflow_old": "(ნაწილი 4, პუნქტი 5)",
        "workflow_new": "(მე-4 თავის მე-5 პუნქტი)",
        "finance_old": "(ნაწილი 4, პუნქტი 4)",
        "finance_new": "(მე-4 თავის მე-4 პუნქტი)",
    },
}

_BLOCKS = ("workflow", "finance")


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
        ("agreements", "0038_agreement_booking_page"),
    ]

    operations = [
        migrations.RunPython(apply_forward, apply_reverse),
    ]

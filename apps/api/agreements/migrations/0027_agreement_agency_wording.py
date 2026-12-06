"""Вписывает агентскую формулировку и строку адреса в активные шаблоны договора.

Черновик под юр-ревью (Фаза 0): «Партнёр уполномочивает Платформу как коммерческого
агента принимать оплату от клиентов от имени Партнёра; собранные суммы за вычетом
комиссии удерживаются в пользу Партнёра и перечисляются по графику». Основа лицензионного
исключения (агент ≠ e-money). Правки таргетированные и идемпотентные: применяются только
если исходный блок найден (админ-правки не затираются).
"""

from django.db import migrations


_AGENCY = {
    "en": {
        "fin_old": (
            "## 4. Financial Terms\n\n"
            "1. The Platform retains a commission of **{{ commission_percent }}%** of the service value.\n"
            "2. Payment to the Partner is made after confirmation of service delivery.\n"
            "3. Payments are made regularly (e.g., once a week) for rendered services."
        ),
        "fin_new": (
            "## 4. Financial Terms\n\n"
            "1. The Partner authorizes the Platform to act as the Partner's commercial agent and to "
            "accept payment from clients on behalf of the Partner.\n"
            "2. The Platform retains a commission of **{{ commission_percent }}%** of the service value. "
            "Sums collected from clients, net of that commission, are held for the benefit of the Partner "
            "and remitted to the Partner on schedule.\n"
            "3. Payment to the Partner is made after confirmation of service delivery.\n"
            "4. Payments are made regularly (e.g., once a week) for rendered services."
        ),
        "op_old": "- **Operator:** {{ operator_legal_name }}\n- Email:",
        "op_new": "- **Operator:** {{ operator_legal_name }}\n- Address: {{ operator_address }}\n- Email:",
    },
    "ru": {
        "fin_old": (
            "## 4. Финансовые условия\n\n"
            "1. Платформа удерживает комиссию **{{ commission_percent }}%** от стоимости услуги.\n"
            "2. Выплата Партнёру производится после подтверждения оказания услуги.\n"
            "3. Выплаты производятся регулярно (например, раз в неделю) за оказанные услуги."
        ),
        "fin_new": (
            "## 4. Финансовые условия\n\n"
            "1. Партнёр уполномочивает Платформу действовать как коммерческий агент Партнёра и "
            "принимать оплату от клиентов от имени Партнёра.\n"
            "2. Платформа удерживает комиссию **{{ commission_percent }}%** от стоимости услуги. "
            "Собранные от клиентов суммы за вычетом этой комиссии удерживаются в пользу Партнёра "
            "и перечисляются Партнёру по графику.\n"
            "3. Выплата Партнёру производится после подтверждения оказания услуги.\n"
            "4. Выплаты производятся регулярно (например, раз в неделю) за оказанные услуги."
        ),
        "op_old": "- **Оператор:** {{ operator_legal_name }}\n- Email:",
        "op_new": "- **Оператор:** {{ operator_legal_name }}\n- Адрес: {{ operator_address }}\n- Email:",
    },
    "ka": {
        "fin_old": (
            "## 4. ფინანსური პირობები\n\n"
            "1. პლატფორმა იტოვებს საკომისიოს **{{ commission_percent }}%** სერვისის ღირებულებიდან.\n"
            "2. პარტნიორზე გადახდა ხორციელდება სერვისის გაწევის დადასტურების შემდეგ.\n"
            "3. გადახდები ხდება რეგულარულად (მაგ., კვირაში ერთხელ) გაწეული მომსახურებისთვის."
        ),
        "fin_new": (
            "## 4. ფინანსური პირობები\n\n"
            "1. პარტნიორი უფლებას აძლევს პლატფორმას იმოქმედოს პარტნიორის კომერციული აგენტის სახით "
            "და მიიღოს გადახდა კლიენტებისგან პარტნიორის სახელით.\n"
            "2. პლატფორმა იტოვებს საკომისიოს **{{ commission_percent }}%** სერვისის ღირებულებიდან. "
            "კლიენტებისგან შეგროვებული თანხები ამ საკომისიოს გამოკლებით ინახება პარტნიორის სასარგებლოდ "
            "და ერიცხება პარტნიორს გრაფიკის მიხედვით.\n"
            "3. პარტნიორზე გადახდა ხორციელდება სერვისის გაწევის დადასტურების შემდეგ.\n"
            "4. გადახდები ხდება რეგულარულად (მაგ., კვირაში ერთხელ) გაწეული მომსახურებისთვის."
        ),
        "op_old": "- **ოპერატორი:** {{ operator_legal_name }}\n- Email:",
        "op_new": "- **ოპერატორი:** {{ operator_legal_name }}\n- მისამართი: {{ operator_address }}\n- Email:",
    },
}


def _rewrite(apps, forward: bool):
    AgreementTemplate = apps.get_model("agreements", "AgreementTemplate")
    for lang, repl in _AGENCY.items():
        pairs = [("fin_old", "fin_new"), ("op_old", "op_new")]
        for tpl in AgreementTemplate.objects.filter(language=lang):
            content = tpl.content or ""
            changed = False
            for old_key, new_key in pairs:
                src, dst = (repl[old_key], repl[new_key]) if forward else (repl[new_key], repl[old_key])
                if src in content:
                    content = content.replace(src, dst)
                    changed = True
            if changed:
                tpl.content = content
                tpl.save(update_fields=["content"])


def apply_forward(apps, schema_editor):
    _rewrite(apps, forward=True)


def apply_reverse(apps, schema_editor):
    _rewrite(apps, forward=False)


class Migration(migrations.Migration):

    dependencies = [
        ("agreements", "0026_operatorprofile_address"),
    ]

    operations = [
        migrations.RunPython(apply_forward, apply_reverse),
    ]

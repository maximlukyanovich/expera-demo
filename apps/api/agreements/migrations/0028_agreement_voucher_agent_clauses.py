"""Расширяет блок «Финансовые условия» договора под voucher-mode + модель B (disclosed agent).

Черновик под юр-ревью (Фаза 1). Дополняет агентскую формулировку (0027):
- Партнёр — фактический продавец/исполнитель услуги (модель B);
- получение оплаты Платформой погашает обязательство клиента перед Партнёром;
- **цена услуги фиксируется в момент продажи** сертификата (voucher-mode) — Партнёр оказывает
  выбранную услугу по этой цене независимо от изменений в каталоге;
- аллокация возвратов/чарджбэков: право Платформы удерживать резерв / вычитать из будущих
  выплат (partner clawback); ответственность при закрытии Партнёра / невозможности оказания.

Правки таргетированные и идемпотентные: применяются, только если текущий блок (версия 0027)
найден целиком — админ-правки не затираются. Обратимо (reverse восстанавливает версию 0027).
"""

from django.db import migrations


_CLAUSES = {
    "en": {
        "fin_old": (
            "## 4. Financial Terms\n\n"
            "1. The Partner authorizes the Platform to act as the Partner's commercial agent and to "
            "accept payment from clients on behalf of the Partner.\n"
            "2. The Platform retains a commission of **{{ commission_percent }}%** of the service value. "
            "Sums collected from clients, net of that commission, are held for the benefit of the Partner "
            "and remitted to the Partner on schedule.\n"
            "3. Payment to the Partner is made after confirmation of service delivery.\n"
            "4. Payments are made regularly (e.g., once a week) for rendered services."
        ),
        "fin_new": (
            "## 4. Financial Terms\n\n"
            "1. The Partner is the seller and provider of the service. The Partner authorizes the Platform "
            "to act as the Partner's commercial agent and to accept payment from clients on behalf of the "
            "Partner; receipt of payment by the Platform discharges the client's payment obligation to the "
            "Partner.\n"
            "2. The service price is fixed at the moment the certificate is sold; the Partner delivers the "
            "selected service at that price regardless of later changes in the catalogue.\n"
            "3. The Platform retains a commission of **{{ commission_percent }}%** of the service value. "
            "Sums collected from clients, net of that commission, are held for the benefit of the Partner "
            "and remitted to the Partner on schedule.\n"
            "4. Payment to the Partner is made after confirmation of service delivery. The Platform may "
            "withhold a reserve or deduct refunds and chargebacks attributable to the Partner from future "
            "payments; if the Partner cannot deliver the service or ceases operations, the Platform may "
            "refund the client and recover the corresponding amount from the Partner.\n"
            "5. Payments are made regularly (e.g., once a week) for rendered services."
        ),
    },
    "ru": {
        "fin_old": (
            "## 4. Финансовые условия\n\n"
            "1. Партнёр уполномочивает Платформу действовать как коммерческий агент Партнёра и "
            "принимать оплату от клиентов от имени Партнёра.\n"
            "2. Платформа удерживает комиссию **{{ commission_percent }}%** от стоимости услуги. "
            "Собранные от клиентов суммы за вычетом этой комиссии удерживаются в пользу Партнёра "
            "и перечисляются Партнёру по графику.\n"
            "3. Выплата Партнёру производится после подтверждения оказания услуги.\n"
            "4. Выплаты производятся регулярно (например, раз в неделю) за оказанные услуги."
        ),
        "fin_new": (
            "## 4. Финансовые условия\n\n"
            "1. Партнёр является продавцом и исполнителем услуги. Партнёр уполномочивает Платформу "
            "действовать как коммерческий агент Партнёра и принимать оплату от клиентов от имени "
            "Партнёра; получение оплаты Платформой погашает обязательство клиента по оплате перед "
            "Партнёром.\n"
            "2. Цена услуги фиксируется в момент продажи сертификата; Партнёр оказывает выбранную "
            "услугу по этой цене независимо от последующих изменений в каталоге.\n"
            "3. Платформа удерживает комиссию **{{ commission_percent }}%** от стоимости услуги. "
            "Собранные от клиентов суммы за вычетом этой комиссии удерживаются в пользу Партнёра "
            "и перечисляются Партнёру по графику.\n"
            "4. Выплата Партнёру производится после подтверждения оказания услуги. Платформа вправе "
            "удерживать резерв или вычитать возвраты и чарджбэки, относящиеся к Партнёру, из будущих "
            "выплат; если Партнёр не может оказать услугу или прекращает деятельность, Платформа "
            "вправе вернуть средства клиенту и взыскать соответствующую сумму с Партнёра.\n"
            "5. Выплаты производятся регулярно (например, раз в неделю) за оказанные услуги."
        ),
    },
    "ka": {
        "fin_old": (
            "## 4. ფინანსური პირობები\n\n"
            "1. პარტნიორი უფლებას აძლევს პლატფორმას იმოქმედოს პარტნიორის კომერციული აგენტის სახით "
            "და მიიღოს გადახდა კლიენტებისგან პარტნიორის სახელით.\n"
            "2. პლატფორმა იტოვებს საკომისიოს **{{ commission_percent }}%** სერვისის ღირებულებიდან. "
            "კლიენტებისგან შეგროვებული თანხები ამ საკომისიოს გამოკლებით ინახება პარტნიორის სასარგებლოდ "
            "და ერიცხება პარტნიორს გრაფიკის მიხედვით.\n"
            "3. პარტნიორზე გადახდა ხორციელდება სერვისის გაწევის დადასტურების შემდეგ.\n"
            "4. გადახდები ხდება რეგულარულად (მაგ., კვირაში ერთხელ) გაწეული მომსახურებისთვის."
        ),
        "fin_new": (
            "## 4. ფინანსური პირობები\n\n"
            "1. პარტნიორი არის სერვისის გამყიდველი და შემსრულებელი. პარტნიორი უფლებას აძლევს "
            "პლატფორმას იმოქმედოს პარტნიორის კომერციული აგენტის სახით და მიიღოს გადახდა კლიენტებისგან "
            "პარტნიორის სახელით; პლატფორმის მიერ გადახდის მიღება წყვეტს კლიენტის გადახდის ვალდებულებას "
            "პარტნიორის წინაშე.\n"
            "2. სერვისის ფასი ფიქსირდება სერტიფიკატის გაყიდვის მომენტში; პარტნიორი აწვდის არჩეულ "
            "სერვისს ამ ფასად, კატალოგში შემდგომი ცვლილებების მიუხედავად.\n"
            "3. პლატფორმა იტოვებს საკომისიოს **{{ commission_percent }}%** სერვისის ღირებულებიდან. "
            "კლიენტებისგან შეგროვებული თანხები ამ საკომისიოს გამოკლებით ინახება პარტნიორის სასარგებლოდ "
            "და ერიცხება პარტნიორს გრაფიკის მიხედვით.\n"
            "4. პარტნიორზე გადახდა ხორციელდება სერვისის გაწევის დადასტურების შემდეგ. პლატფორმა "
            "უფლებამოსილია დაიკავოს რეზერვი ან გამოაკლოს პარტნიორთან დაკავშირებული დაბრუნებები და "
            "chargeback-ები მომავალი გადახდებიდან; თუ პარტნიორი ვერ ახორციელებს სერვისს ან წყვეტს "
            "საქმიანობას, პლატფორმას შეუძლია დააბრუნოს თანხა კლიენტს და აღადგინოს შესაბამისი თანხა "
            "პარტნიორისგან.\n"
            "5. გადახდები ხდება რეგულარულად (მაგ., კვირაში ერთხელ) გაწეული მომსახურებისთვის."
        ),
    },
}


def _rewrite(apps, forward: bool):
    AgreementTemplate = apps.get_model("agreements", "AgreementTemplate")
    for lang, repl in _CLAUSES.items():
        src, dst = (repl["fin_old"], repl["fin_new"]) if forward else (repl["fin_new"], repl["fin_old"])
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
        ("agreements", "0027_agreement_agency_wording"),
    ]

    operations = [
        migrations.RunPython(apply_forward, apply_reverse),
    ]

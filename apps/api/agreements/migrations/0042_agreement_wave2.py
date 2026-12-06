"""Волна 2 юридического ревью: пауза, breakage, регресс, заверения, survival.

Четыре добавления, одобренные владельцем 2026-08-22 с условием «не усложнять и
не пугать партнёров»: суммарно десять коротких предложений, без штрафов и
boilerplate. Формулировки — консенсус двух независимых ИИ-проверок, края
финализированы консервативно (план — `docs/local/legal-review/`).

- **§3 п.6 — пауза продаж.** У Платформы не было права приостановить продажу
  новых сертификатов проблемного партнёра, хотя клиентский AUP такое право
  уже декларировал — договор был уже собственных публичных правил. Пауза не
  затрагивает проданное.
- **§4 п.7 — отложить спорную выплату.** Не резерв и не удержание: конкретная
  спорная выплата просто ещё не становится причитающейся, остальные выплаты
  не затрагиваются.
- **§4 п.8 — breakage.** По истёкшим без оказания Услуги сертификатам выплата
  Партнёру не производится — раньше это только подразумевалось воронкой
  «выплата после оказания». Вопрос принадлежности остатка и его налогового
  учёта остаётся открытым (бухгалтер/юрист), пункт его не решает.
- **§4 п.9 — узкий регресс.** Если после выплаты деньги были возвращены
  Покупателю из-за нарушения Партнёра, Партнёр возвращает выплату — в пределах
  полученного, только при его вине, без права Платформы удерживать другие
  выплаты. Это НЕ clawback/резерв, от которых модель отказалась: до выплаты
  с Партнёра по-прежнему ничего не удерживается.
- **§6 пп.4–5 — заверения и данные.** Партнёр подтверждает регистрацию,
  разрешения и полномочия подписанта; данные Получателей использует только
  для брони, оказания Услуги и законных обязанностей. (Сама Платформа
  персональных данных Получателя партнёру не передаёт — он получает их от
  Получателя напрямую.)
- **§7 — survival.** Расторжение прекращает новые продажи, но не обязательства
  по уже проданному; если Услуга стала невозможна — работает §4 п.5 (возврат
  за счёт средств Платформы, без удержаний с Партнёра).

Вставки якорятся на пару «последний пункт раздела + заголовок следующего»,
поэтому повторный прогон не дублирует текст. Обратимо. `version` не бампим.
"""

from django.db import migrations


_CLAUSES = {
    "ru": {
        "pause_old": (
            "5. Партнёр заранее сообщает Платформе, если перестаёт оказывать какую-либо Услугу или "
            "меняет её условия. Каталог ведёт Платформа. Если такая Услуга уже оплачена, Платформа "
            "урегулирует это с Покупателем сама (раздел 4, пункт 5) — удержаний с Партнёра не "
            "производится.\n\n## 4. Финансовые условия"
        ),
        "pause_new": (
            "5. Партнёр заранее сообщает Платформе, если перестаёт оказывать какую-либо Услугу или "
            "меняет её условия. Каталог ведёт Платформа. Если такая Услуга уже оплачена, Платформа "
            "урегулирует это с Покупателем сама (раздел 4, пункт 5) — удержаний с Партнёра не "
            "производится.\n"
            "6. Платформа вправе временно приостановить размещение Услуги и продажу новых "
            "сертификатов, если есть основания полагать, что Услуга недоступна, сведения о ней "
            "устарели, Партнёр не отвечает на обращения либо требуется проверка жалобы; о "
            "приостановке и её причине Платформа сообщает Партнёру. Приостановка не затрагивает "
            "обязательства по уже проданным сертификатам.\n\n## 4. Финансовые условия"
        ),
        "payout_old": (
            "6. Выплаты производятся регулярно (например, раз в неделю) за оказанные Услуги."
            "\n\n## 5. No-show"
        ),
        "payout_new": (
            "6. Выплаты производятся регулярно (например, раз в неделю) за оказанные Услуги.\n"
            "7. Если до выплаты возник обоснованный спор о факте оказания конкретной Услуги или о "
            "неявке, Платформа может отложить соответствующую выплату на разумный срок, необходимый "
            "для проверки; другие выплаты Партнёру это не затрагивает.\n"
            "8. По сертификатам, срок действия которых истёк без оказания Услуги, выплата Партнёру "
            "не производится.\n"
            "9. Если после выплаты Партнёру средства по соответствующей операции были возвращены "
            "Покупателю или списаны с Платформы из-за неоказания или ненадлежащего оказания Услуги "
            "Партнёром либо недостоверного подтверждения оказания Услуги или неявки, Партнёр "
            "возмещает Платформе списанную сумму в пределах полученной им выплаты. Это правило не "
            "применяется, если возврат возник по причинам, не зависящим от Партнёра, и не даёт "
            "Платформе права удерживать другие выплаты."
            "\n\n## 5. No-show"
        ),
        "warranty_old": "3. Соглашение не является эксклюзивным.\n\n## 7. Срок и расторжение",
        "warranty_new": (
            "3. Соглашение не является эксклюзивным.\n"
            "4. Партнёр подтверждает, что зарегистрирован как юридическое лицо или индивидуальный "
            "предприниматель, имеет разрешения и лицензии, необходимые для оказания размещённых "
            "Услуг, а лицо, подписывающее соглашение, уполномочено действовать от имени Партнёра.\n"
            "5. Сведения о Получателях, полученные при бронировании и оказании Услуг, Партнёр "
            "использует только для бронирования, оказания Услуги и исполнения предусмотренных "
            "законодательством обязанностей."
            "\n\n## 7. Срок и расторжение"
        ),
        "survival_old": (
            "{% if notice_period_label %} (рекомендуется не менее чем за {{ notice_period_label }})"
            "{% endif %}, без штрафов.\n\n## 8. Заключение соглашения"
        ),
        "survival_new": (
            "{% if notice_period_label %} (рекомендуется не менее чем за {{ notice_period_label }})"
            "{% endif %}, без штрафов.\n\n"
            "Расторжение соглашения прекращает размещение и продажу новых сертификатов, но не "
            "прекращает обязательства по сертификатам, проданным до даты расторжения: Партнёр "
            "оказывает соответствующие Услуги на согласованных условиях, если это объективно "
            "возможно. Если Услуга более не может быть оказана, Партнёр незамедлительно сообщает "
            "об этом Платформе и применяется пункт 5 раздела 4.\n\n## 8. Заключение соглашения"
        ),
    },
    "en": {
        "pause_old": (
            "5. The Partner informs the Platform in advance if it stops providing any Service or "
            "changes its terms. The catalog is maintained by the Platform. If such a Service has "
            "already been paid for, the Platform settles this with the Buyer itself (section 4, "
            "clause 5) — no amounts are withheld from the Partner.\n\n## 4. Financial Terms"
        ),
        "pause_new": (
            "5. The Partner informs the Platform in advance if it stops providing any Service or "
            "changes its terms. The catalog is maintained by the Platform. If such a Service has "
            "already been paid for, the Platform settles this with the Buyer itself (section 4, "
            "clause 5) — no amounts are withheld from the Partner.\n"
            "6. The Platform may temporarily suspend the listing of a Service and the sale of new "
            "certificates where there is reason to believe the Service is unavailable, its details "
            "are out of date, the Partner is unresponsive, or a complaint needs to be reviewed; the "
            "Platform informs the Partner of the suspension and its reason. A suspension does not "
            "affect obligations under certificates already sold.\n\n## 4. Financial Terms"
        ),
        "payout_old": (
            "6. Payments are made regularly (e.g., once a week) for rendered Services."
            "\n\n## 5. No-show"
        ),
        "payout_new": (
            "6. Payments are made regularly (e.g., once a week) for rendered Services.\n"
            "7. If, before a payout, a substantiated dispute arises about whether a specific "
            "Service was delivered or a no-show occurred, the Platform may defer that payout for a "
            "reasonable period needed to review the matter; other payouts to the Partner are not "
            "affected.\n"
            "8. No payout is made to the Partner for certificates that expired without the Service "
            "being delivered.\n"
            "9. If, after a payout to the Partner, the funds for the relevant transaction were "
            "refunded to the Buyer or debited from the Platform because the Partner failed to "
            "deliver or properly deliver the Service, or falsely confirmed delivery or a no-show, "
            "the Partner reimburses the Platform for the debited amount up to the payout received. "
            "This does not apply where the refund arose for reasons not attributable to the "
            "Partner, and it does not entitle the Platform to withhold other payouts."
            "\n\n## 5. No-show"
        ),
        "warranty_old": "3. This agreement is non-exclusive.\n\n## 7. Term and Termination",
        "warranty_new": (
            "3. This agreement is non-exclusive.\n"
            "4. The Partner confirms that it is duly registered as a legal entity or an individual "
            "entrepreneur, holds the permits and licences required to provide the listed Services, "
            "and that the person signing this agreement is authorised to act on the Partner's "
            "behalf.\n"
            "5. The Partner uses information about Recipients obtained in the course of booking and "
            "providing Services only for the booking, the provision of the Service and the "
            "performance of obligations imposed by law."
            "\n\n## 7. Term and Termination"
        ),
        "survival_old": (
            "{% if notice_period_label %} (recommended at least {{ notice_period_label }})"
            "{% endif %}, without penalties.\n\n## 8. Conclusion of the Agreement"
        ),
        "survival_new": (
            "{% if notice_period_label %} (recommended at least {{ notice_period_label }})"
            "{% endif %}, without penalties.\n\n"
            "Termination of this agreement ends the listing and the sale of new certificates, but "
            "does not end the obligations under certificates sold before the termination date: the "
            "Partner provides the relevant Services on the agreed terms where objectively possible. "
            "If a Service can no longer be provided, the Partner informs the Platform without delay "
            "and clause 5 of section 4 applies.\n\n## 8. Conclusion of the Agreement"
        ),
    },
    "ka": {
        "pause_old": (
            "5. პარტნიორი წინასწარ ატყობინებს პლატფორმას, თუ წყვეტს რომელიმე მომსახურების გაწევას "
            "ან ცვლის მის პირობებს. კატალოგს მართავს პლატფორმა. თუ ასეთი მომსახურების საფასური "
            "უკვე გადახდილია, პლატფორმა თავად აგვარებს საკითხს მყიდველთან (პუნქტი 4.5); "
            "პარტნიორისგან თანხის დაკავება არ ხდება.\n\n## 4. ფინანსური პირობები"
        ),
        "pause_new": (
            "5. პარტნიორი წინასწარ ატყობინებს პლატფორმას, თუ წყვეტს რომელიმე მომსახურების გაწევას "
            "ან ცვლის მის პირობებს. კატალოგს მართავს პლატფორმა. თუ ასეთი მომსახურების საფასური "
            "უკვე გადახდილია, პლატფორმა თავად აგვარებს საკითხს მყიდველთან (პუნქტი 4.5); "
            "პარტნიორისგან თანხის დაკავება არ ხდება.\n"
            "6. პლატფორმას უფლება აქვს, დროებით შეაჩეროს მომსახურების განთავსება და ახალი "
            "სერტიფიკატების გაყიდვა, თუ არსებობს საფუძველი ვარაუდისთვის, რომ მომსახურება "
            "მიუწვდომელია, მისი მონაცემები მოძველებულია, პარტნიორი არ პასუხობს ან საჭიროა "
            "საჩივრის შემოწმება; შეჩერებისა და მისი მიზეზის შესახებ პლატფორმა ატყობინებს "
            "პარტნიორს. შეჩერება არ ეხება უკვე გაყიდულ სერტიფიკატებთან დაკავშირებულ "
            "ვალდებულებებს.\n\n## 4. ფინანსური პირობები"
        ),
        "payout_old": (
            "6. გადახდები ხდება რეგულარულად (მაგ., კვირაში ერთხელ) გაწეული მომსახურებისთვის."
            "\n\n## 5. მიმღების გამოუცხადებლობა (no-show)"
        ),
        "payout_new": (
            "6. გადახდები ხდება რეგულარულად (მაგ., კვირაში ერთხელ) გაწეული მომსახურებისთვის.\n"
            "7. თუ გადახდამდე წარმოიშვა დასაბუთებული დავა კონკრეტული მომსახურების გაწევის ან "
            "გამოუცხადებლობის ფაქტთან დაკავშირებით, პლატფორმას შეუძლია გადადოს შესაბამისი გადახდა "
            "შემოწმებისთვის საჭირო გონივრული ვადით; ეს არ ეხება პარტნიორის სხვა გადახდებს.\n"
            "8. სერტიფიკატებზე, რომელთა მოქმედების ვადა ამოიწურა მომსახურების გაწევის გარეშე, "
            "პარტნიორს გადახდა არ ერიცხება.\n"
            "9. თუ პარტნიორისთვის გადახდის შემდეგ შესაბამისი ოპერაციის თანხა დაუბრუნდა მყიდველს "
            "ან ჩამოეჭრა პლატფორმას იმის გამო, რომ პარტნიორმა არ გაწია ან არასათანადოდ გაწია "
            "მომსახურება, ან არასწორად დაადასტურა მომსახურების გაწევა ან გამოუცხადებლობა, "
            "პარტნიორი უბრუნებს პლატფორმას ჩამოჭრილ თანხას მის მიერ მიღებული გადახდის ფარგლებში. "
            "ეს წესი არ გამოიყენება, თუ დაბრუნება წარმოიშვა პარტნიორისგან დამოუკიდებელი "
            "მიზეზებით, და არ ანიჭებს პლატფორმას სხვა გადახდების დაკავების უფლებას."
            "\n\n## 5. მიმღების გამოუცხადებლობა (no-show)"
        ),
        "warranty_old": "3. ხელშეკრულება არ არის ექსკლუზიური.\n\n## 7. ვადა და შეწყვეტა",
        "warranty_new": (
            "3. ხელშეკრულება არ არის ექსკლუზიური.\n"
            "4. პარტნიორი ადასტურებს, რომ რეგისტრირებულია იურიდიულ პირად ან ინდივიდუალურ მეწარმედ, "
            "აქვს განთავსებული მომსახურების გაწევისთვის საჭირო ნებართვები და ლიცენზიები, ხოლო "
            "ხელშეკრულების ხელმომწერი უფლებამოსილია იმოქმედოს პარტნიორის სახელით.\n"
            "5. მიმღებების შესახებ მონაცემებს, რომლებსაც პარტნიორი იღებს დაჯავშნისა და "
            "მომსახურების გაწევისას, ის იყენებს მხოლოდ დაჯავშნისთვის, მომსახურების გაწევისთვის "
            "და კანონმდებლობით დაკისრებული მოვალეობების შესასრულებლად."
            "\n\n## 7. ვადა და შეწყვეტა"
        ),
        "survival_old": (
            "{% if notice_period_label %} (რეკომენდებულია არანაკლებ {{ notice_period_label }} ადრე)"
            "{% endif %}, ჯარიმის გარეშე.\n\n## 8. ხელშეკრულების დადება"
        ),
        "survival_new": (
            "{% if notice_period_label %} (რეკომენდებულია არანაკლებ {{ notice_period_label }} ადრე)"
            "{% endif %}, ჯარიმის გარეშე.\n\n"
            "ხელშეკრულების შეწყვეტა წყვეტს განთავსებას და ახალი სერტიფიკატების გაყიდვას, მაგრამ "
            "არ წყვეტს ვალდებულებებს შეწყვეტის თარიღამდე გაყიდულ სერტიფიკატებზე: პარტნიორი უწევს "
            "შესაბამის მომსახურებას შეთანხმებული პირობებით, თუ ეს ობიექტურად შესაძლებელია. თუ "
            "მომსახურების გაწევა აღარ არის შესაძლებელი, პარტნიორი დაუყოვნებლივ ატყობინებს ამის "
            "შესახებ პლატფორმას და გამოიყენება მე-4 თავის მე-5 პუნქტი.\n\n## 8. ხელშეკრულების დადება"
        ),
    },
}

_BLOCKS = ("pause", "payout", "warranty", "survival")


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
        ("agreements", "0041_agreement_wave1"),
    ]

    operations = [
        migrations.RunPython(apply_forward, apply_reverse),
    ]

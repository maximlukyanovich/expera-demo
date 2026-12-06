"""Убирает clawback из §4 и согласует термины договора с офертой.

Трек C. Приводит партнёрский договор к модели experience-voucher и к терминам
оферты:

- **§4 (Финансовые условия):** убирает clawback — право Платформы удерживать
  резерв / вычитать возвраты и чарджбэки / взыскивать с Партнёра (введено в
  0028). По модели выплата Партнёру идёт только после оказания услуги или
  no-show; удерживать с Партнёра нечего, резерв не формируется. При
  недоступности услуги — возврат Покупателю либо (по согласию Получателя)
  равноценная альтернатива за счёт удержанных Платформой средств, без удержаний
  с Партнёра. Согласовано с офертой §6.4/6.5 и §5.4/5.5.
- **§1 (Стороны):** вводит термины «Покупатель»/«Получатель» дословно как в
  оферте (раньше клиентская сторона была строчным «клиент», «Получателя» не
  было вовсе).
- **§2/§3/§5:** «клиент» → «Покупатель» (кто оплачивает) / «Получатель» (кто
  предъявляет сертификат к исполнению).

Правки таргетированные и идемпотентные: применяются, только если текущий блок
найден целиком (админ-правки не затираются). Обратимо. `version` не бампим.
KA — вычитка носителем отдельно (реестр L9).
"""

from django.db import migrations


# Блоки правок per язык. Каждый (old → new) — независимый идемпотентный replace.
_CLAUSES = {
    "en": {
        # --- §1: ввести термины «Покупатель»/«Получатель».
        #     Якорим на начало §2, чтобы old НЕ была подстрокой new
        #     (иначе повторный forward задублировал бы термины). ---
        "parties_old": (
            "have entered into this agreement as follows.\n\n"
            "## 2. Subject of the Agreement"
        ),
        "parties_new": (
            "have entered into this agreement as follows.\n\n"
            "**Buyer** — the person who paid for the gift certificate.\n\n"
            "**Recipient** — the person who uses the certificate to obtain the service "
            "from the Partner (may be the same as the Buyer).\n\n"
            "## 2. Subject of the Agreement"
        ),
        # --- §2: услуги оказываются Получателям ---
        "subject_old": (
            "2. The Partner provides services to clients referred through the platform."
        ),
        "subject_new": (
            "2. The Partner provides services to Recipients referred through the platform."
        ),
        # --- §3: клиент → Покупатель (оплата) / Получатель (активация, бронь) ---
        "workflow_old": (
            "1. The client pays for a gift certificate on the {{ platform_name }} platform.\n"
            "2. Before activation, the client cannot see the Partner's contact details.\n"
            "3. After activation, the client contacts the Partner and books the service.\n"
        ),
        "workflow_new": (
            "1. The Buyer pays for a gift certificate on the {{ platform_name }} platform.\n"
            "2. Before activation, the Recipient cannot see the Partner's contact details.\n"
            "3. After activation, the Recipient contacts the Partner and books the service.\n"
        ),
        # --- §4: убрать clawback ---
        "fin_old": (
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
        "fin_new": (
            "## 4. Financial Terms\n\n"
            "1. The Partner is the seller and provider of the service. The Partner authorizes the Platform "
            "to act as the Partner's commercial agent and to accept payment from buyers on behalf of the "
            "Partner; receipt of payment by the Platform discharges the Buyer's payment obligation to the "
            "Partner.\n"
            "2. The service price is fixed at the moment the certificate is sold; the Partner delivers the "
            "selected service at that price regardless of later changes in the catalogue.\n"
            "3. The Platform retains a commission of **{{ commission_percent }}%** of the service value. "
            "The amount paid by the Buyer is held by the Platform until the service is delivered.\n"
            "4. The Platform remits to the Partner the price of the service, net of the commission, after "
            "the service is delivered or after the Recipient's no-show for a confirmed booking (no-show, "
            "section 5), which is treated as use of the certificate. Until one of these events occurs, no "
            "payout is made; no amounts are withheld from the Partner and no reserve is formed.\n"
            "5. If the paid service cannot be delivered (including where the Partner has ceased to offer it "
            "or has ceased operations), the Buyer is refunded the amount paid or, by agreement with the "
            "Recipient, is provided an equivalent alternative — from the funds held by the Platform. For "
            "the Partner this involves no deductions: it simply does not receive payment for a service that "
            "was not delivered.\n"
            "6. Payments are made regularly (e.g., once a week) for rendered services."
        ),
        # --- §5: клиент → Получатель ---
        "noshow_old": (
            "If the Partner confirmed a booking but the client did not show up (no-show), the service is "
            "considered rendered and the Partner receives payment."
        ),
        "noshow_new": (
            "If the Partner confirmed a booking but the Recipient did not show up (no-show), the service is "
            "considered rendered and the Partner receives payment."
        ),
    },
    "ru": {
        "parties_old": (
            "заключили настоящее соглашение о нижеследующем.\n\n"
            "## 2. Предмет соглашения"
        ),
        "parties_new": (
            "заключили настоящее соглашение о нижеследующем.\n\n"
            "**Покупатель** — лицо, оплатившее подарочный сертификат.\n\n"
            "**Получатель** — лицо, использующее сертификат для получения услуги у Партнёра "
            "(может совпадать с Покупателем).\n\n"
            "## 2. Предмет соглашения"
        ),
        "subject_old": (
            "2. Партнёр оказывает услуги клиентам, направленным через платформу."
        ),
        "subject_new": (
            "2. Партнёр оказывает услуги Получателям, направленным через платформу."
        ),
        "workflow_old": (
            "1. Клиент оплачивает подарочный сертификат на платформе {{ platform_name }}.\n"
            "2. До активации клиент не видит контактные данные Партнёра.\n"
            "3. После активации клиент связывается с Партнёром и бронирует услугу.\n"
        ),
        "workflow_new": (
            "1. Покупатель оплачивает подарочный сертификат на платформе {{ platform_name }}.\n"
            "2. До активации Получатель не видит контактные данные Партнёра.\n"
            "3. После активации Получатель связывается с Партнёром и бронирует услугу.\n"
        ),
        "fin_old": (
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
        "fin_new": (
            "## 4. Финансовые условия\n\n"
            "1. Партнёр является продавцом и исполнителем услуги. Партнёр уполномочивает Платформу "
            "действовать как коммерческий агент Партнёра и принимать оплату от покупателей от имени "
            "Партнёра; получение оплаты Платформой погашает обязательство Покупателя по оплате перед "
            "Партнёром.\n"
            "2. Цена услуги фиксируется в момент продажи сертификата; Партнёр оказывает выбранную "
            "услугу по этой цене независимо от последующих изменений в каталоге.\n"
            "3. Платформа удерживает комиссию **{{ commission_percent }}%** от стоимости услуги. "
            "Уплаченные Покупателем средства удерживаются Платформой до момента оказания услуги.\n"
            "4. Платформа перечисляет Партнёру стоимость услуги за вычетом комиссии после оказания "
            "услуги либо после неявки Получателя на подтверждённое бронирование (no-show, раздел 5), "
            "которая приравнивается к использованию сертификата. До наступления одного из указанных "
            "событий выплата не производится; при этом никакие суммы с Партнёра не удерживаются и "
            "резерв не формируется.\n"
            "5. Если оплаченная услуга не может быть оказана (в том числе если Партнёр прекратил её "
            "оказание или деятельность), Покупателю возвращаются уплаченные средства либо, по "
            "согласованию с Получателем, предоставляется равноценная альтернатива — за счёт удержанных "
            "Платформой средств. Для Партнёра это проходит без удержаний: он не получает выплату за "
            "неоказанную услугу.\n"
            "6. Выплаты производятся регулярно (например, раз в неделю) за оказанные услуги."
        ),
        "noshow_old": (
            "Если Партнёр подтвердил бронирование, но клиент не пришёл (no-show), услуга считается "
            "оказанной и Партнёр получает выплату."
        ),
        "noshow_new": (
            "Если Партнёр подтвердил бронирование, но Получатель не пришёл (no-show), услуга считается "
            "оказанной и Партнёр получает выплату."
        ),
    },
    "ka": {
        "parties_old": (
            "აფორმებენ წინამდებარე ხელშეკრულებას შემდეგი პირობებით.\n\n"
            "## 2. ხელშეკრულების საგანი"
        ),
        "parties_new": (
            "აფორმებენ წინამდებარე ხელშეკრულებას შემდეგი პირობებით.\n\n"
            "**მყიდველი** — პირი, რომელმაც გადაიხადა სასაჩუქრე სერტიფიკატის ღირებულება.\n\n"
            "**მიმღები** — პირი, რომელიც იყენებს სერტიფიკატს პარტნიორისგან მომსახურების მისაღებად "
            "(შეიძლება ემთხვეოდეს მყიდველს).\n\n"
            "## 2. ხელშეკრულების საგანი"
        ),
        "subject_old": (
            "2. პარტნიორი ეწევა მომსახურებას პლატფორმის მიერ მიწოდებულ კლიენტებს."
        ),
        "subject_new": (
            "2. პარტნიორი ეწევა მომსახურებას პლატფორმის მიერ მიწოდებულ მიმღებებს."
        ),
        "workflow_old": (
            "1. კლიენტი იხდის სასაჩუქრე სერტიფიკატის ღირებულებას {{ platform_name }}-ის პლატფორმაზე.\n"
            "2. აქტივაციამდე კლიენტი ვერ ხედავს პარტნიორის საკონტაქტო მონაცემებს.\n"
            "3. აქტივაციის შემდეგ კლიენტი უკავშირდება პარტნიორს და ჯავშნის სერვისს.\n"
        ),
        "workflow_new": (
            "1. მყიდველი იხდის სასაჩუქრე სერტიფიკატის ღირებულებას {{ platform_name }}-ის პლატფორმაზე.\n"
            "2. აქტივაციამდე მიმღები ვერ ხედავს პარტნიორის საკონტაქტო მონაცემებს.\n"
            "3. აქტივაციის შემდეგ მიმღები უკავშირდება პარტნიორს და ჯავშნის სერვისს.\n"
        ),
        "fin_old": (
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
        "fin_new": (
            "## 4. ფინანსური პირობები\n\n"
            "1. პარტნიორი არის სერვისის გამყიდველი და შემსრულებელი. პარტნიორი უფლებას აძლევს "
            "პლატფორმას იმოქმედოს პარტნიორის კომერციული აგენტის სახით და მიიღოს გადახდა მყიდველებისგან "
            "პარტნიორის სახელით; პლატფორმის მიერ გადახდის მიღება წყვეტს მყიდველის გადახდის ვალდებულებას "
            "პარტნიორის წინაშე.\n"
            "2. სერვისის ფასი ფიქსირდება სერტიფიკატის გაყიდვის მომენტში; პარტნიორი აწვდის არჩეულ "
            "სერვისს ამ ფასად, კატალოგში შემდგომი ცვლილებების მიუხედავად.\n"
            "3. პლატფორმა იტოვებს საკომისიოს **{{ commission_percent }}%** სერვისის ღირებულებიდან. "
            "მყიდველის მიერ გადახდილი თანხა ინახება პლატფორმაზე მომსახურების გაწევის მომენტამდე.\n"
            "4. პლატფორმა პარტნიორს ურიცხავს სერვისის ღირებულებას, საკომისიოს გამოკლებით, სერვისის "
            "გაწევის შემდეგ ან მიმღების მიერ დადასტურებულ ჯავშანზე გამოუცხადებლობის შემდეგ (no-show, "
            "მე-5 თავი), რაც სერტიფიკატის გამოყენებად ითვლება. აღნიშნული მოვლენებიდან ერთ-ერთის "
            "დადგომამდე გადახდა არ ხდება; პარტნიორს არანაირი თანხა არ ეკავება და რეზერვი არ იქმნება.\n"
            "5. თუ გადახდილი სერვისი ვერ იქნება გაწეული (მათ შორის, თუ პარტნიორმა შეწყვიტა მისი "
            "შეთავაზება ან საქმიანობა), მყიდველს უბრუნდება გადახდილი თანხა ან, მიმღებთან შეთანხმებით, "
            "მიეწოდება ტოლფასი ალტერნატივა — პლატფორმის მიერ დაკავებული თანხებიდან. პარტნიორისთვის ეს "
            "ხდება დაკავების გარეშე: ის უბრალოდ არ იღებს გადახდას გაუწეველი სერვისისთვის.\n"
            "6. გადახდები ხდება რეგულარულად (მაგ., კვირაში ერთხელ) გაწეული მომსახურებისთვის."
        ),
        "noshow_old": (
            "თუ პარტნიორმა დაადასტურა ჯავშანი, მაგრამ კლიენტი არ გამოცხადდა (no-show), სერვისი ითვლება "
            "გაწეულად და პარტნიორი ღებულობს გადახდას."
        ),
        "noshow_new": (
            "თუ პარტნიორმა დაადასტურა ჯავშანი, მაგრამ მიმღები არ გამოცხადდა (no-show), სერვისი ითვლება "
            "გაწეულად და პარტნიორი ღებულობს გადახდას."
        ),
    },
}

# Порядок блоков не важен — каждый независимый идемпотентный replace.
_BLOCKS = ("parties", "subject", "workflow", "fin", "noshow")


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
        ("agreements", "0028_agreement_voucher_agent_clauses"),
    ]

    operations = [
        migrations.RunPython(apply_forward, apply_reverse),
    ]

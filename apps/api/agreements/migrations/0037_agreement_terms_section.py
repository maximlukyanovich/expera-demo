"""Собирает термины договора в один раздел и разводит коды сертификата и активации.

Трек C, продолжение. Четыре независимых правки по замечаниям владельца:

- **§1 → «Стороны и термины».** Определения («Покупатель», «Получатель»,
  «Услуга») лежали внутри §1 «Стороны» отдельными абзацами: формально это
  читалось так, будто Покупатель и Получатель — стороны соглашения, а они не
  стороны. Термины переезжают под собственный подзаголовок и оформляются
  списком. Нумерация разделов **не сдвигается** — перекрёстная ссылка
  «раздел 4, пункт 5» в §3 п.5 остаётся верной.
- **Термины пишутся единообразно.** Термин был введён с заглавной («Услуга»),
  а дальше по тексту шёл строчными («стоимость услуги», «оказывает выбранную
  услугу»). В документе с определениями строчное написание читается как обычное
  слово, а не как определённый термин, — и §4 п.2 снова становился
  двусмысленным ровно в том месте, которое закрывала 0036. В KA заглавных букв
  нет, поэтому там та же задача решается единым словом: «სერვისი» вместо
  чередования с «მომსახურება».
- **«активация» → «активация сертификата».** Без предмета фраза «до активации»
  не говорит, что именно активируется. Вводим термин «Активация сертификата» и
  раскрываем предмет при первом упоминании в §3.
- **«по коду сертификата» → «по коду активации».** Фактическая ошибка: на
  странице активации Партнёр вводит `CertificateActivation.redemption_code`
  (в интерфейсе — «Код активации»), а не номер сертификата
  `Certificate.short_code` формата `EX-123456`. Это разные коды: код активации
  одноразовый и привязан к конкретной активации, номер сертификата постоянный и
  напечатан на самом сертификате. Вводим термин «Код активации».

Финансовый раздел по существу не трогаем: меняются только регистр терминов и
слово «клиентов» → «Покупателей» в §2 (термина «клиент» в договоре нет).

Правки таргетированные и идемпотентные: применяются, только если текущий блок
найден целиком (админ-правки не затираются). Обратимо. `version` не бампим —
подписанные договоры хранят собственный `snapshot_content`.
KA — вычитка носителем отдельно (реестр L9).
"""

from django.db import migrations


# Блоки правок per язык. Каждый (old → new) — независимый идемпотентный replace.
# Ни один old не является подстрокой своего new, иначе повторный forward
# задублировал бы вставку.
_CLAUSES = {
    "ru": {
        # --- §1: заголовок ---
        "heading_old": "\n## 1. Стороны\n\n",
        "heading_new": "\n## 1. Стороны и термины\n\n",
        # --- §1: определения списком + «Активация сертификата», «Код активации».
        #     Якорим на заголовок §2, чтобы old не был подстрокой new. ---
        "terms_old": (
            "**Покупатель** — лицо, оплатившее подарочный сертификат.\n\n"
            "**Получатель** — лицо, использующее сертификат для получения услуги у Партнёра "
            "(может совпадать с Покупателем).\n\n"
            "**Услуга** — впечатление Партнёра в конкретном исполнении, выбранном Покупателем "
            "при покупке: количество человек, продолжительность и иные доступные для выбора "
            "параметры. Различные исполнения одного впечатления являются разными Услугами, даже "
            "если представлены в каталоге на одной странице. Выбранная Услуга указывается в "
            "сертификате и на странице активации.\n\n"
            "## 2. Предмет соглашения"
        ),
        "terms_new": (
            "В настоящем соглашении используются следующие термины:\n\n"
            "- **Покупатель** — лицо, оплатившее подарочный сертификат.\n"
            "- **Получатель** — лицо, использующее сертификат для получения Услуги у Партнёра "
            "(может совпадать с Покупателем).\n"
            "- **Услуга** — впечатление Партнёра в конкретном исполнении, выбранном Покупателем "
            "при покупке: количество человек, продолжительность и иные доступные для выбора "
            "параметры. Различные исполнения одного впечатления являются разными Услугами, даже "
            "если представлены в каталоге на одной странице. Выбранная Услуга указывается в "
            "сертификате и на странице активации.\n"
            "- **Активация сертификата** — действие Получателя на Платформе, которое открывает "
            "контактные данные Партнёра и запускает бронирование выбранной Услуги.\n"
            "- **Код активации** — код, который Платформа выдаёт при активации сертификата и "
            "который Получатель сообщает Партнёру; по этому коду Партнёр открывает страницу "
            "активации, подтверждает бронирование и факт оказания Услуги.\n\n"
            "## 2. Предмет соглашения"
        ),
        # --- §2: термины с заглавной, «клиентов» → «Покупателей» ---
        "subject_old": (
            "1. Платформа предоставляет возможность размещения услуг Партнёра в каталоге "
            "{{ platform_name }} и привлекает клиентов через продажу подарочных сертификатов.\n"
            "2. Партнёр оказывает услуги Получателям, направленным через платформу."
        ),
        "subject_new": (
            "1. Платформа предоставляет возможность размещения Услуг Партнёра в каталоге "
            "{{ platform_name }} и привлекает Покупателей через продажу подарочных сертификатов.\n"
            "2. Партнёр оказывает Услуги Получателям, направленным через платформу."
        ),
        # --- §3: предмет активации + код активации ---
        "workflow_old": (
            "2. До активации Получатель не видит контактные данные Партнёра.\n"
            "3. После активации Получатель связывается с Партнёром и бронирует услугу.\n"
            "4. Партнёр подтверждает бронирование и факт оказания услуги через страницу активации "
            "(по коду сертификата)."
        ),
        "workflow_new": (
            "2. До активации сертификата Получатель не видит контактные данные Партнёра.\n"
            "3. После активации сертификата Получатель связывается с Партнёром и бронирует "
            "выбранную Услугу.\n"
            "4. Партнёр подтверждает бронирование и факт оказания Услуги через страницу активации "
            "(по коду активации)."
        ),
        # --- §4: только регистр терминов, существо не меняется ---
        "finance_old": (
            "1. Партнёр является продавцом и исполнителем услуги. Партнёр уполномочивает Платформу "
            "действовать как коммерческий агент Партнёра и принимать оплату от покупателей от "
            "имени Партнёра; получение оплаты Платформой погашает обязательство Покупателя по "
            "оплате перед Партнёром.\n"
            "2. Цена услуги фиксируется в момент продажи сертификата; Партнёр оказывает выбранную "
            "услугу по этой цене независимо от последующих изменений в каталоге.\n"
            "3. Платформа удерживает комиссию **{{ commission_percent }}%** от стоимости услуги. "
            "Уплаченные Покупателем средства удерживаются Платформой до момента оказания услуги.\n"
            "4. Платформа перечисляет Партнёру стоимость услуги за вычетом комиссии после оказания "
            "услуги либо после неявки Получателя на подтверждённое бронирование (no-show, "
            "раздел 5), которая приравнивается к использованию сертификата."
        ),
        "finance_new": (
            "1. Партнёр является продавцом и исполнителем Услуги. Партнёр уполномочивает Платформу "
            "действовать как коммерческий агент Партнёра и принимать оплату от Покупателей от "
            "имени Партнёра; получение оплаты Платформой погашает обязательство Покупателя по "
            "оплате перед Партнёром.\n"
            "2. Цена Услуги фиксируется в момент продажи сертификата; Партнёр оказывает выбранную "
            "Услугу по этой цене независимо от последующих изменений в каталоге.\n"
            "3. Платформа удерживает комиссию **{{ commission_percent }}%** от стоимости Услуги. "
            "Уплаченные Покупателем средства удерживаются Платформой до момента оказания Услуги.\n"
            "4. Платформа перечисляет Партнёру стоимость Услуги за вычетом комиссии после оказания "
            "Услуги либо после неявки Получателя на подтверждённое бронирование (no-show, "
            "раздел 5), которая приравнивается к использованию сертификата."
        ),
        "refund_old": (
            "5. Если оплаченная услуга не может быть оказана (в том числе если Партнёр прекратил "
            "её оказание или деятельность), Покупателю возвращаются уплаченные средства либо, по "
            "согласованию с Получателем, предоставляется равноценная альтернатива — за счёт "
            "удержанных Платформой средств. Для Партнёра это проходит без удержаний: он не "
            "получает выплату за неоказанную услугу.\n"
            "6. Выплаты производятся регулярно (например, раз в неделю) за оказанные услуги."
        ),
        "refund_new": (
            "5. Если оплаченная Услуга не может быть оказана (в том числе если Партнёр прекратил "
            "её оказание или деятельность), Покупателю возвращаются уплаченные средства либо, по "
            "согласованию с Получателем, предоставляется равноценная альтернатива — за счёт "
            "удержанных Платформой средств. Для Партнёра это проходит без удержаний: он не "
            "получает выплату за неоказанную Услугу.\n"
            "6. Выплаты производятся регулярно (например, раз в неделю) за оказанные Услуги."
        ),
        # --- §5 ---
        "noshow_old": (
            "Если Партнёр подтвердил бронирование, но Получатель не пришёл (no-show), услуга "
            "считается оказанной и Партнёр получает выплату."
        ),
        "noshow_new": (
            "Если Партнёр подтвердил бронирование, но Получатель не пришёл (no-show), Услуга "
            "считается оказанной и Партнёр получает выплату."
        ),
        # --- §6 ---
        "general_old": (
            "1. Партнёр самостоятельно оказывает услуги и отвечает за их качество.\n"
            "2. Платформа не вмешивается в процесс оказания услуг."
        ),
        "general_new": (
            "1. Партнёр самостоятельно оказывает Услуги и отвечает за их качество.\n"
            "2. Платформа не вмешивается в процесс оказания Услуг."
        ),
    },
    "en": {
        "heading_old": "\n## 1. Parties\n\n",
        "heading_new": "\n## 1. Parties and Definitions\n\n",
        "terms_old": (
            "**Buyer** — the person who paid for the gift certificate.\n\n"
            "**Recipient** — the person who uses the certificate to obtain the service from the "
            "Partner (may be the same as the Buyer).\n\n"
            "**Service** — the Partner's experience in the specific configuration chosen by the "
            "Buyer at the time of purchase: the number of participants, the duration and any other "
            "selectable parameters. Different configurations of the same experience are different "
            "Services, even where the catalog presents them on a single page. The chosen Service is "
            "stated in the certificate and on the activation page.\n\n"
            "## 2. Subject of the Agreement"
        ),
        "terms_new": (
            "The following terms are used in this agreement:\n\n"
            "- **Buyer** — the person who paid for the gift certificate.\n"
            "- **Recipient** — the person who uses the certificate to obtain the Service from the "
            "Partner (may be the same as the Buyer).\n"
            "- **Service** — the Partner's experience in the specific configuration chosen by the "
            "Buyer at the time of purchase: the number of participants, the duration and any other "
            "selectable parameters. Different configurations of the same experience are different "
            "Services, even where the catalog presents them on a single page. The chosen Service is "
            "stated in the certificate and on the activation page.\n"
            "- **Certificate Activation** — the Recipient's action on the Platform that reveals the "
            "Partner's contact details and starts the booking of the chosen Service.\n"
            "- **Activation Code** — the code issued by the Platform when the certificate is "
            "activated and passed by the Recipient to the Partner; using that code the Partner "
            "opens the activation page and confirms the booking and the fact of Service "
            "delivery.\n\n"
            "## 2. Subject of the Agreement"
        ),
        "subject_old": (
            "1. The Platform provides the opportunity to list the Partner's services in the "
            "{{ platform_name }} catalog and attracts clients through the sale of gift "
            "certificates.\n"
            "2. The Partner provides services to Recipients referred through the platform."
        ),
        "subject_new": (
            "1. The Platform provides the opportunity to list the Partner's Services in the "
            "{{ platform_name }} catalog and attracts Buyers through the sale of gift "
            "certificates.\n"
            "2. The Partner provides Services to Recipients referred through the platform."
        ),
        "workflow_old": (
            "2. Before activation, the Recipient cannot see the Partner's contact details.\n"
            "3. After activation, the Recipient contacts the Partner and books the service.\n"
            "4. The Partner confirms the booking and the fact of service delivery via the "
            "activation page (using the certificate code)."
        ),
        "workflow_new": (
            "2. Before activation of the certificate, the Recipient cannot see the Partner's "
            "contact details.\n"
            "3. After activation of the certificate, the Recipient contacts the Partner and books "
            "the chosen Service.\n"
            "4. The Partner confirms the booking and the fact of Service delivery via the "
            "activation page (using the activation code)."
        ),
        "finance_old": (
            "1. The Partner is the seller and provider of the service. The Partner authorizes the "
            "Platform to act as the Partner's commercial agent and to accept payment from buyers on "
            "behalf of the Partner; receipt of payment by the Platform discharges the Buyer's "
            "payment obligation to the Partner.\n"
            "2. The service price is fixed at the moment the certificate is sold; the Partner "
            "delivers the selected service at that price regardless of later changes in the "
            "catalogue.\n"
            "3. The Platform retains a commission of **{{ commission_percent }}%** of the service "
            "value. The amount paid by the Buyer is held by the Platform until the service is "
            "delivered.\n"
            "4. The Platform remits to the Partner the price of the service, net of the commission, "
            "after the service is delivered or after the Recipient's no-show for a confirmed "
            "booking (no-show, section 5), which is treated as use of the certificate."
        ),
        "finance_new": (
            "1. The Partner is the seller and provider of the Service. The Partner authorizes the "
            "Platform to act as the Partner's commercial agent and to accept payment from Buyers on "
            "behalf of the Partner; receipt of payment by the Platform discharges the Buyer's "
            "payment obligation to the Partner.\n"
            "2. The Service price is fixed at the moment the certificate is sold; the Partner "
            "delivers the chosen Service at that price regardless of later changes in the "
            "catalogue.\n"
            "3. The Platform retains a commission of **{{ commission_percent }}%** of the Service "
            "value. The amount paid by the Buyer is held by the Platform until the Service is "
            "delivered.\n"
            "4. The Platform remits to the Partner the price of the Service, net of the commission, "
            "after the Service is delivered or after the Recipient's no-show for a confirmed "
            "booking (no-show, section 5), which is treated as use of the certificate."
        ),
        "refund_old": (
            "5. If the paid service cannot be delivered (including where the Partner has ceased to "
            "offer it or has ceased operations), the Buyer is refunded the amount paid or, by "
            "agreement with the Recipient, is provided an equivalent alternative — from the funds "
            "held by the Platform. For the Partner this involves no deductions: it simply does not "
            "receive payment for a service that was not delivered.\n"
            "6. Payments are made regularly (e.g., once a week) for rendered services."
        ),
        "refund_new": (
            "5. If the paid Service cannot be delivered (including where the Partner has ceased to "
            "offer it or has ceased operations), the Buyer is refunded the amount paid or, by "
            "agreement with the Recipient, is provided an equivalent alternative — from the funds "
            "held by the Platform. For the Partner this involves no deductions: it simply does not "
            "receive payment for a Service that was not delivered.\n"
            "6. Payments are made regularly (e.g., once a week) for rendered Services."
        ),
        "noshow_old": (
            "If the Partner confirmed a booking but the Recipient did not show up (no-show), the "
            "service is considered rendered and the Partner receives payment."
        ),
        "noshow_new": (
            "If the Partner confirmed a booking but the Recipient did not show up (no-show), the "
            "Service is considered rendered and the Partner receives payment."
        ),
        "general_old": (
            "1. The Partner independently renders services and is responsible for their quality.\n"
            "2. The Platform does not interfere in the service delivery process."
        ),
        "general_new": (
            "1. The Partner independently renders Services and is responsible for their quality.\n"
            "2. The Platform does not interfere in the Service delivery process."
        ),
    },
    "ka": {
        "heading_old": "\n## 1. მხარეები\n\n",
        "heading_new": "\n## 1. მხარეები და ტერმინები\n\n",
        "terms_old": (
            "**მყიდველი** — პირი, რომელმაც გადაიხადა სასაჩუქრე სერტიფიკატის ღირებულება.\n\n"
            "**მიმღები** — პირი, რომელიც იყენებს სერტიფიკატს პარტნიორისგან მომსახურების მისაღებად "
            "(შეიძლება ემთხვეოდეს მყიდველს).\n\n"
            "**სერვისი** — პარტნიორის გამოცდილება მყიდველის მიერ შეძენისას არჩეული კონკრეტული "
            "კონფიგურაციით: ადამიანების რაოდენობა, ხანგრძლივობა და არჩევანისთვის ხელმისაწვდომი სხვა "
            "პარამეტრები. ერთი და იმავე გამოცდილების სხვადასხვა კონფიგურაცია სხვადასხვა სერვისია, "
            "მაშინაც კი, როცა კატალოგი მათ ერთ გვერდზე წარმოადგენს. არჩეული სერვისი მითითებულია "
            "სერტიფიკატში და აქტივაციის გვერდზე.\n\n"
            "## 2. ხელშეკრულების საგანი"
        ),
        "terms_new": (
            "წინამდებარე ხელშეკრულებაში გამოიყენება შემდეგი ტერმინები:\n\n"
            "- **მყიდველი** — პირი, რომელმაც გადაიხადა სასაჩუქრე სერტიფიკატის ღირებულება.\n"
            "- **მიმღები** — პირი, რომელიც იყენებს სერტიფიკატს პარტნიორისგან სერვისის მისაღებად "
            "(შეიძლება ემთხვეოდეს მყიდველს).\n"
            "- **სერვისი** — პარტნიორის გამოცდილება მყიდველის მიერ შეძენისას არჩეული კონკრეტული "
            "კონფიგურაციით: ადამიანების რაოდენობა, ხანგრძლივობა და არჩევანისთვის ხელმისაწვდომი სხვა "
            "პარამეტრები. ერთი და იმავე გამოცდილების სხვადასხვა კონფიგურაცია სხვადასხვა სერვისია, "
            "მაშინაც კი, როცა კატალოგი მათ ერთ გვერდზე წარმოადგენს. არჩეული სერვისი მითითებულია "
            "სერტიფიკატში და აქტივაციის გვერდზე.\n"
            "- **სერტიფიკატის აქტივაცია** — მიმღების მოქმედება პლატფორმაზე, რომელიც ხსნის "
            "პარტნიორის საკონტაქტო მონაცემებს და იწყებს არჩეული სერვისის დაჯავშნას.\n"
            "- **აქტივაციის კოდი** — კოდი, რომელსაც პლატფორმა გასცემს სერტიფიკატის აქტივაციისას და "
            "რომელსაც მიმღები აცნობებს პარტნიორს; ამ კოდით პარტნიორი ხსნის აქტივაციის გვერდს და "
            "ადასტურებს ჯავშანს და სერვისის გაწევის ფაქტს.\n\n"
            "## 2. ხელშეკრულების საგანი"
        ),
        "subject_old": (
            "1. პლატფორმა უზრუნველყოფს პარტნიორის სერვისების განთავსებას {{ platform_name }}-ის "
            "კატალოგში და სასაჩუქრე სერტიფიკატების გაყიდვით კლიენტების მოზიდვას.\n"
            "2. პარტნიორი ეწევა მომსახურებას პლატფორმის მიერ მიწოდებულ მიმღებებს."
        ),
        "subject_new": (
            "1. პლატფორმა უზრუნველყოფს პარტნიორის სერვისების განთავსებას {{ platform_name }}-ის "
            "კატალოგში და სასაჩუქრე სერტიფიკატების გაყიდვით მყიდველების მოზიდვას.\n"
            "2. პარტნიორი აწვდის სერვისებს პლატფორმის მიერ მიწოდებულ მიმღებებს."
        ),
        "workflow_old": (
            "2. აქტივაციამდე მიმღები ვერ ხედავს პარტნიორის საკონტაქტო მონაცემებს.\n"
            "3. აქტივაციის შემდეგ მიმღები უკავშირდება პარტნიორს და ჯავშნის სერვისს.\n"
            "4. პარტნიორი ადასტურებს ჯავშანს და სერვისის გაწევას აქტივაციის გვერდზე "
            "(სერტიფიკატის კოდით)."
        ),
        "workflow_new": (
            "2. სერტიფიკატის აქტივაციამდე მიმღები ვერ ხედავს პარტნიორის საკონტაქტო მონაცემებს.\n"
            "3. სერტიფიკატის აქტივაციის შემდეგ მიმღები უკავშირდება პარტნიორს და ჯავშნის არჩეულ "
            "სერვისს.\n"
            "4. პარტნიორი ადასტურებს ჯავშანს და სერვისის გაწევას აქტივაციის გვერდზე "
            "(აქტივაციის კოდით)."
        ),
        "finance_old": (
            "3. პლატფორმა იტოვებს საკომისიოს **{{ commission_percent }}%** სერვისის ღირებულებიდან. "
            "მყიდველის მიერ გადახდილი თანხა ინახება პლატფორმაზე მომსახურების გაწევის მომენტამდე."
        ),
        "finance_new": (
            "3. პლატფორმა იტოვებს საკომისიოს **{{ commission_percent }}%** სერვისის ღირებულებიდან. "
            "მყიდველის მიერ გადახდილი თანხა ინახება პლატფორმაზე სერვისის გაწევის მომენტამდე."
        ),
        "refund_old": (
            "6. გადახდები ხდება რეგულარულად (მაგ., კვირაში ერთხელ) გაწეული მომსახურებისთვის."
        ),
        "refund_new": (
            "6. გადახდები ხდება რეგულარულად (მაგ., კვირაში ერთხელ) გაწეული სერვისებისთვის."
        ),
        "noshow_old": (
            "თუ პარტნიორმა დაადასტურა ჯავშანი, მაგრამ მიმღები არ გამოცხადდა (no-show), სერვისი "
            "ითვლება გაწეულად და პარტნიორი ღებულობს გადახდას."
        ),
        # §5 в KA уже использует «სერვისი» — оставляем как есть, чтобы блок не был пустым
        # replace'ом: ниже он отфильтровывается равенством old == new.
        "noshow_new": (
            "თუ პარტნიორმა დაადასტურა ჯავშანი, მაგრამ მიმღები არ გამოცხადდა (no-show), სერვისი "
            "ითვლება გაწეულად და პარტნიორი ღებულობს გადახდას."
        ),
        "general_old": (
            "1. პარტნიორი დამოუკიდებლად ეწევა მომსახურებას და პასუხს აგებს მის ხარისხზე.\n"
            "2. პლატფორმა არ ერევა მომსახურების გაწევის პროცესში."
        ),
        "general_new": (
            "1. პარტნიორი დამოუკიდებლად აწვდის სერვისებს და პასუხს აგებს მათ ხარისხზე.\n"
            "2. პლატფორმა არ ერევა სერვისის გაწევის პროცესში."
        ),
    },
}

_BLOCKS = (
    "heading",
    "terms",
    "subject",
    "workflow",
    "finance",
    "refund",
    "noshow",
    "general",
)


def _rewrite(apps, forward: bool):
    AgreementTemplate = apps.get_model("agreements", "AgreementTemplate")
    for lang, repl in _CLAUSES.items():
        for block in _BLOCKS:
            old, new = repl[f"{block}_old"], repl[f"{block}_new"]
            if old == new:
                continue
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
        ("agreements", "0036_agreement_define_service"),
    ]

    operations = [
        migrations.RunPython(apply_forward, apply_reverse),
    ]

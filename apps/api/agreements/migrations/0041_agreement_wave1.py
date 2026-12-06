"""Волна 1 юридического ревью: полномочия агента, no-show, замена, e-signing.

Итог перекрёстной проверки «мы ↔ ChatGPT» против грузинского права (разбор —
`docs/local/legal-review/claude-assessment.md`, план —
`docs/local/legal-review/implementation-plan.md`). Четыре консенсусных блока:

- **§4 п.1 — полный объём агентских полномочий.** Пункт давал Платформе право
  лишь «принимать оплату», тогда как фактически она размещает предложения,
  заключает от имени Партнёра договоры с Покупателями, отменяет сертификаты и
  возвращает средства. ГК Грузии допускает сделки через представителя; объём
  полномочий надёжнее выражать явно — это ядро disclosed-agent-модели.
- **§5 — условие своевременного предупреждения для no-show.** Договор давал
  Партнёру право на выплату при любой неявке, а оферта §5.3 фиксирует no-show
  только если Получатель не предупредил в согласованный срок (без срока —
  за 24 часа). Договор был шире оферты — источник спора, где Платформа между
  двумя своими же документами.
- **§4 п.5 — «равноценная альтернатива» → модель оферты (ru/en).** Оферта §5.5
  допускает замену на услугу НЕ ДОРОЖЕ уплаченной, в т.ч. дешевле без возврата
  разницы — это не «равноценная». KA-версия уже исправлена миграцией 0040;
  этот блок устраняет межъязыковой дрейф.
- **§8 — заключение соглашения как оно работает.** Мессенджер как способ
  акцепта удалён по решению владельца (фактически используется только
  электронное подписание по ссылке со снимком). Описано электронное
  подписание, юридическая сила электронной подписи (закон Грузии об
  электронных документах допускает соглашение сторон о её силе) и языковая
  оговорка: составлено на en/ru/ka, преимущество — английский текст (дисклеймер
  в UI подписания уже показывается; оговорка дублируется в теле, чтобы снять
  спор о том, входил ли UI-дисклеймер в договорённость).

Правки таргетированные и идемпотентные, обратимые. `version` не бампим —
подписанные соглашения хранят снимки.
"""

from django.db import migrations


_CLAUSES = {
    "ru": {
        "agent_old": (
            "1. Партнёр является продавцом и исполнителем Услуги. Партнёр уполномочивает Платформу "
            "действовать как коммерческий агент Партнёра и принимать оплату от Покупателей от имени "
            "Партнёра; получение оплаты Платформой погашает обязательство Покупателя по оплате перед "
            "Партнёром."
        ),
        "agent_new": (
            "1. Партнёр является продавцом и исполнителем Услуги. Партнёр уполномочивает Платформу "
            "действовать в качестве его коммерческого агента: размещать предложения об Услугах "
            "Партнёра, заключать от имени Партнёра договоры с Покупателями посредством продажи "
            "подарочных сертификатов, принимать от Покупателей оплату от имени и в пользу Партнёра, "
            "а также отменять сертификаты и возвращать средства в случаях, предусмотренных "
            "применимой к соответствующей покупке Публичной офертой Expera и законодательством. "
            "Получение оплаты Платформой погашает обязательство Покупателя по оплате перед Партнёром."
        ),
        "replace_old": (
            "5. Если оплаченная Услуга не может быть оказана (в том числе если Партнёр прекратил её "
            "оказание или деятельность), Покупателю возвращаются уплаченные средства либо, по "
            "согласованию с Получателем, предоставляется равноценная альтернатива — за счёт "
            "удержанных Платформой средств. Для Партнёра это проходит без удержаний: он не получает "
            "выплату за неоказанную Услугу."
        ),
        "replace_new": (
            "5. Если оплаченная Услуга не может быть оказана (в том числе если Партнёр прекратил её "
            "оказание или деятельность), Платформа возвращает Покупателю уплаченные средства либо, "
            "по согласованию с Получателем, аннулирует сертификат и оформляет новый сертификат на "
            "другую Услугу стоимостью не выше уплаченной суммы — в соответствии с Публичной офертой "
            "и за счёт удержанных Платформой средств. Для Партнёра это проходит без удержаний: он "
            "не получает выплату за неоказанную Услугу."
        ),
        "noshow_old": (
            "Если Партнёр подтвердил бронирование, но Получатель не пришёл (no-show), Услуга "
            "считается оказанной и Партнёр получает выплату."
        ),
        "noshow_new": (
            "Если Партнёр подтвердил бронирование, а Получатель не явился и не сообщил Партнёру о "
            "переносе или отмене в согласованный срок, а если такой срок не был согласован — не "
            "позднее чем за 24 часа до бронирования, фиксируется неявка (no-show). В этом случае "
            "Услуга считается оказанной для целей расчётов по настоящему соглашению, сертификат "
            "считается использованным и Партнёр получает выплату."
        ),
        "accept_head_old": "## 8. Принятие\n",
        "accept_head_new": "## 8. Заключение соглашения\n",
        "accept_old": (
            "Соглашение считается принятым после письменного подтверждения Партнёра "
            "(email / мессенджер) либо после подписания документа."
        ),
        "accept_new": (
            "Соглашение считается заключённым после его электронного подписания Партнёром по "
            "предоставленной Платформой ссылке либо после собственноручного подписания документа. "
            "Стороны соглашаются, что электронный документ и электронная подпись, сформированные в "
            "предусмотренном Платформой порядке, имеют юридическую силу подписанного письменного "
            "документа; подписанная редакция сохраняется Платформой без последующего изменения.\n\n"
            "Соглашение составлено на английском, русском и грузинском языках. В случае расхождений "
            "преимущественную силу имеет текст на английском языке."
        ),
    },
    "en": {
        "agent_old": (
            "1. The Partner is the seller and provider of the Service. The Partner authorizes the "
            "Platform to act as the Partner's commercial agent and to accept payment from Buyers on "
            "behalf of the Partner; receipt of payment by the Platform discharges the Buyer's "
            "payment obligation to the Partner."
        ),
        "agent_new": (
            "1. The Partner is the seller and provider of the Service. The Partner authorises the "
            "Platform to act as its commercial agent: to list offers for the Partner's Services, to "
            "enter into contracts with Buyers on the Partner's behalf through the sale of gift "
            "certificates, to accept payment from Buyers on the Partner's behalf and for its "
            "benefit, and to cancel certificates and process refunds in the cases provided for by "
            "the Expera Public Offer applicable to the relevant purchase and by law. Receipt of "
            "payment by the Platform discharges the Buyer's payment obligation to the Partner."
        ),
        "replace_old": (
            "5. If the paid Service cannot be delivered (including where the Partner has ceased to "
            "offer it or has ceased operations), the Buyer is refunded the amount paid or, by "
            "agreement with the Recipient, is provided an equivalent alternative — from the funds "
            "held by the Platform. For the Partner this involves no deductions: it simply does not "
            "receive payment for a Service that was not delivered."
        ),
        "replace_new": (
            "5. If the paid Service cannot be delivered (including where the Partner has ceased to "
            "offer it or has ceased operations), the Platform refunds the Buyer the amount paid or, "
            "by agreement with the Recipient, cancels the certificate and issues a new certificate "
            "for another Service priced no higher than the amount paid — in accordance with the "
            "Public Offer and from the funds held by the Platform. For the Partner this involves no "
            "deductions: it simply does not receive payment for a Service that was not delivered."
        ),
        "noshow_old": (
            "If the Partner confirmed a booking but the Recipient did not show up (no-show), the "
            "Service is considered rendered and the Partner receives payment."
        ),
        "noshow_new": (
            "If the Partner confirmed a booking and the Recipient did not attend and did not notify "
            "the Partner about rescheduling or cancellation within the agreed period or, where no "
            "such period was agreed, at least 24 hours before the booking, a no-show is recorded. "
            "In that case the Service is considered rendered for settlement purposes under this "
            "agreement, the certificate is considered used and the Partner receives the payout."
        ),
        "accept_head_old": "## 8. Acceptance\n",
        "accept_head_new": "## 8. Conclusion of the Agreement\n",
        "accept_old": (
            "This agreement is considered accepted after the Partner confirms in writing "
            "(email / messenger) or by signing the document."
        ),
        "accept_new": (
            "This agreement is considered concluded once the Partner signs it electronically via "
            "the link provided by the Platform, or signs the document by hand. The parties agree "
            "that an electronic document and electronic signature created in the manner provided by "
            "the Platform have the legal force of a signed written document; the signed version is "
            "stored by the Platform without subsequent modification.\n\n"
            "This agreement is drawn up in English, Russian and Georgian. In the event of any "
            "discrepancy, the English text prevails."
        ),
    },
    "ka": {
        "agent_old": (
            "1. პარტნიორი არის მომსახურების გამყიდველი და შემსრულებელი. პარტნიორი უფლებას აძლევს "
            "პლატფორმას იმოქმედოს პარტნიორის კომერციული აგენტის სახით და მიიღოს გადახდა "
            "მყიდველებისგან პარტნიორის სახელით; პლატფორმის მიერ გადახდის მიღება წყვეტს მყიდველის "
            "გადახდის ვალდებულებას პარტნიორის წინაშე."
        ),
        "agent_new": (
            "1. პარტნიორი არის მომსახურების გამყიდველი და შემსრულებელი. პარტნიორი ანიჭებს "
            "პლატფორმას უფლებამოსილებას, იმოქმედოს მისი კომერციული აგენტის სახით: განათავსოს "
            "პარტნიორის მომსახურების შეთავაზებები, პარტნიორის სახელით დადოს ხელშეკრულებები "
            "მყიდველებთან სასაჩუქრე სერტიფიკატების გაყიდვის გზით, მიიღოს მყიდველებისგან გადახდა "
            "პარტნიორის სახელით და მის სასარგებლოდ, აგრეთვე გააუქმოს სერტიფიკატები და დააბრუნოს "
            "თანხები იმ შემთხვევებში, რომლებიც გათვალისწინებულია შესაბამის შესყიდვაზე მოქმედი "
            "Expera-ს საჯარო შეთავაზებით (ოფერტით) და კანონმდებლობით. პლატფორმის მიერ გადახდის "
            "მიღება წყვეტს მყიდველის გადახდის ვალდებულებას პარტნიორის წინაშე."
        ),
        "noshow_old": (
            "თუ პარტნიორმა დაადასტურა ჯავშანი, მაგრამ მიმღები არ გამოცხადდა, მომსახურება ითვლება "
            "გაწეულად და პარტნიორი იღებს გადახდას."
        ),
        "noshow_new": (
            "თუ პარტნიორმა დაადასტურა ჯავშანი, ხოლო მიმღები არ გამოცხადდა და გადატანის ან გაუქმების "
            "შესახებ შეთანხმებულ ვადაში, ხოლო ასეთი ვადის არარსებობისას — ჯავშნამდე არაუგვიანეს "
            "24 საათისა, არ შეატყობინა პარტნიორს, ფიქსირდება გამოუცხადებლობა (no-show). ამ "
            "შემთხვევაში მომსახურება წინამდებარე ხელშეკრულების ანგარიშსწორების მიზნებისთვის "
            "ითვლება გაწეულად, სერტიფიკატი ითვლება გამოყენებულად და პარტნიორი იღებს გადახდას."
        ),
        "accept_old": (
            "ხელშეკრულება დადებულად ითვლება პარტნიორის წერილობითი დადასტურების (ელფოსტა / მესენჯერი) "
            "ან დოკუმენტის ხელმოწერის შემდეგ."
        ),
        "accept_new": (
            "ხელშეკრულება დადებულად ითვლება მას შემდეგ, რაც პარტნიორი ელექტრონულად ხელს მოაწერს მას "
            "პლატფორმის მიერ მოწოდებული ბმულით, ან საკუთარი ხელით მოაწერს ხელს დოკუმენტს. მხარეები "
            "თანხმდებიან, რომ პლატფორმის მიერ გათვალისწინებული წესით შექმნილ ელექტრონულ დოკუმენტსა "
            "და ელექტრონულ ხელმოწერას აქვს ხელმოწერილი წერილობითი დოკუმენტის იურიდიული ძალა; "
            "ხელმოწერილ რედაქციას პლატფორმა ინახავს შემდგომი ცვლილების გარეშე.\n\n"
            "ხელშეკრულება შედგენილია ინგლისურ, რუსულ და ქართულ ენებზე. განსხვავების შემთხვევაში "
            "უპირატესი ძალა აქვს ინგლისურ ტექსტს."
        ),
    },
}

_BLOCKS = {
    "ru": ("agent", "replace", "noshow", "accept_head", "accept"),
    "en": ("agent", "replace", "noshow", "accept_head", "accept"),
    "ka": ("agent", "noshow", "accept"),
}


def _rewrite(apps, forward: bool):
    AgreementTemplate = apps.get_model("agreements", "AgreementTemplate")
    for lang, repl in _CLAUSES.items():
        for block in _BLOCKS[lang]:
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
        ("agreements", "0040_agreement_ka_native_review"),
    ]

    operations = [
        migrations.RunPython(apply_forward, apply_reverse),
    ]

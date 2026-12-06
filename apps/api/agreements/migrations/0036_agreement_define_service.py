"""Вводит в договор термин «Услуга» и обязанность сообщать об изменениях.

Трек C, продолжение. Закрывает асимметрию с офертой (реестр L16).

- **§1 (Стороны):** добавляет определение «Услуга» — дословно по смыслу
  оферты §1: услуга = впечатление в конкретном исполнении, выбранном при
  покупке; разные исполнения одного впечатления — разные Услуги, даже если
  показаны на одной странице каталога. Без этого §4 п.2 («Партнёр оказывает
  выбранную услугу по зафиксированной цене») читался бы на уровне карточки:
  Партнёр мог настаивать, что связан впечатлением, а не вариантом, тогда как
  Оператор по оферте §5.4 уже обязан вернуть Покупателю деньги.
- **§3 (Порядок работы):** добавляет пункт 5 — Партнёр заранее сообщает об
  изменении состава или условий Услуг. Обязанность операционная, не денежная:
  каталог ведёт Платформа (у Партнёра нет доступа в админку), а урегулирование
  с Покупателем идёт за счёт удержанных Платформой средств.

Финансовый раздел **не трогаем**: §4 п.4/п.5 уже устроены партнёро-дружественно
(выплата только после оказания или no-show; при неоказании — возврат или
альтернатива за счёт Платформы, без удержаний с Партнёра и без резерва).

Правки таргетированные и идемпотентные: применяются, только если текущий блок
найден целиком (админ-правки не затираются). Обратимо. `version` не бампим.
KA — вычитка носителем отдельно (реестр L9).
"""

from django.db import migrations


# Блоки правок per язык. Каждый (old → new) — независимый идемпотентный replace.
# Якорим на заголовок следующего раздела, чтобы old НЕ была подстрокой new:
# иначе повторный forward задублировал бы вставку.
_CLAUSES = {
    "ru": {
        "service_old": "## 2. Предмет соглашения",
        "service_new": (
            "**Услуга** — впечатление Партнёра в конкретном исполнении, выбранном Покупателем "
            "при покупке: количество человек, продолжительность и иные доступные для выбора "
            "параметры. Различные исполнения одного впечатления являются разными Услугами, даже "
            "если представлены в каталоге на одной странице. Выбранная Услуга указывается в "
            "сертификате и на странице активации.\n\n"
            "## 2. Предмет соглашения"
        ),
        "notify_old": (
            "4. Партнёр подтверждает бронирование и факт оказания услуги через страницу активации "
            "(по коду сертификата)."
        ),
        "notify_new": (
            "4. Партнёр подтверждает бронирование и факт оказания услуги через страницу активации "
            "(по коду сертификата).\n"
            "5. Партнёр заранее сообщает Платформе, если перестаёт оказывать какую-либо Услугу или "
            "меняет её условия. Каталог ведёт Платформа. Если такая Услуга уже оплачена, Платформа "
            "урегулирует это с Покупателем сама (раздел 4, пункт 5) — удержаний с Партнёра не "
            "производится."
        ),
    },
    "en": {
        "service_old": "## 2. Subject of the Agreement",
        "service_new": (
            "**Service** — the Partner's experience in the specific configuration chosen by the "
            "Buyer at the time of purchase: the number of participants, the duration and any other "
            "selectable parameters. Different configurations of the same experience are different "
            "Services, even where the catalog presents them on a single page. The chosen Service is "
            "stated in the certificate and on the activation page.\n\n"
            "## 2. Subject of the Agreement"
        ),
        "notify_old": (
            "4. The Partner confirms the booking and the fact of service delivery via the activation "
            "page (using the certificate code)."
        ),
        "notify_new": (
            "4. The Partner confirms the booking and the fact of service delivery via the activation "
            "page (using the certificate code).\n"
            "5. The Partner informs the Platform in advance if it stops providing any Service or "
            "changes its terms. The catalog is maintained by the Platform. If such a Service has "
            "already been paid for, the Platform settles this with the Buyer itself (section 4, "
            "clause 5) — no amounts are withheld from the Partner."
        ),
    },
    "ka": {
        "service_old": "## 2. ხელშეკრულების საგანი",
        "service_new": (
            "**სერვისი** — პარტნიორის გამოცდილება მყიდველის მიერ შეძენისას არჩეული კონკრეტული "
            "კონფიგურაციით: ადამიანების რაოდენობა, ხანგრძლივობა და არჩევანისთვის ხელმისაწვდომი სხვა "
            "პარამეტრები. ერთი და იმავე გამოცდილების სხვადასხვა კონფიგურაცია სხვადასხვა სერვისია, "
            "მაშინაც კი, როცა კატალოგი მათ ერთ გვერდზე წარმოადგენს. არჩეული სერვისი მითითებულია "
            "სერტიფიკატში და აქტივაციის გვერდზე.\n\n"
            "## 2. ხელშეკრულების საგანი"
        ),
        "notify_old": (
            "4. პარტნიორი ადასტურებს ჯავშანს და სერვისის გაწევას აქტივაციის გვერდზე "
            "(სერტიფიკატის კოდით)."
        ),
        "notify_new": (
            "4. პარტნიორი ადასტურებს ჯავშანს და სერვისის გაწევას აქტივაციის გვერდზე "
            "(სერტიფიკატის კოდით).\n"
            "5. პარტნიორი წინასწარ ატყობინებს პლატფორმას, თუ წყვეტს რომელიმე სერვისის გაწევას ან "
            "ცვლის მის პირობებს. კატალოგს აწარმოებს პლატფორმა. თუ ასეთი სერვისი უკვე გადახდილია, "
            "პლატფორმა თავად აწესრიგებს საკითხს მყიდველთან (ნაწილი 4, პუნქტი 5) — პარტნიორს თანხა "
            "არ დაუკავდება."
        ),
    },
}

_BLOCKS = ("service", "notify")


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
        ("agreements", "0035_identification_number_wording"),
    ]

    operations = [
        migrations.RunPython(apply_forward, apply_reverse),
    ]

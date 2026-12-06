"""Называет реальные страницы вместо несуществующей «страницы активации».

Договор трижды ссылался на «страницу активации», которой в продукте нет.
Активацию совершает Получатель на странице сертификата; Партнёр вводит код на
экране «Проверка кода активации» (`/partner/redeem`) и попадает на страницу
бронирования (`/partner/activation/<id>`, заголовок «Подтверждение
бронирования»), где подтверждает дату брони и отмечает результат оказания
Услуги. Формулировка стояла в §3 п.4 с ранних редакций, а `0037` затащила её
ещё и в определения «Услуги» и «Кода активации».

Названия взяты из интерфейса, а не придуманы: подсказка партнёру на
`/partner/redeem` дословно говорит «откройте страницу бронирования»
(`partner.redeemPage.description`, `…summaryDescription`).

Заодно две правки формулировок по вычитке владельца:

- **§2 п.1** — у сертификатов не был назван предмет: «привлекает Покупателей
  через продажу подарочных сертификатов» → «путём продажи подарочных
  сертификатов **на эти Услуги**». Без предмета предложение читается
  незаконченным.
- **§4 п.3** — «средства удерживаются до момента оказания Услуги» получает
  ссылку **(раздел 4, пункт 4)**, где описано, что происходит дальше: выплата
  после оказания либо после no-show.

Определение «Кода активации» вдобавок уточняет, что Партнёр подтверждает
**дату** бронирования — именно это он делает на странице (`booking_date`).

Оговорку «даже если представлены в каталоге на одной странице» в определении
«Услуги» сохраняем: она закрывает спор «я обязан впечатлением, а не вариантом»
(реестр L15/L16).

Правки таргетированные и идемпотентные: применяются, только если текущий блок
найден целиком (админ-правки не затираются). Обратимо. `version` не бампим —
подписанные договоры хранят собственный `snapshot_content`.
KA — вычитка носителем отдельно (реестр L9).
"""

from django.db import migrations


# Блоки правок per язык. Каждый (old → new) — независимый идемпотентный replace.
# Ни один old не является подстрокой своего new.
_CLAUSES = {
    "ru": {
        # --- §1, «Услуга»: страница, на которой Партнёр видит проданный вариант ---
        "service_old": "Выбранная Услуга указывается в сертификате и на странице активации.",
        "service_new": "Выбранная Услуга указывается в сертификате и на странице бронирования.",
        # --- §1, «Код активации»: реальная страница + подтверждение даты ---
        "code_old": (
            "по этому коду Партнёр открывает страницу активации, подтверждает бронирование "
            "и факт оказания Услуги."
        ),
        "code_new": (
            "по этому коду Партнёр открывает страницу бронирования, подтверждает дату "
            "бронирования и факт оказания Услуги."
        ),
        # --- §2 п.1: назвать предмет сертификатов ---
        "subject_old": "привлекает Покупателей через продажу подарочных сертификатов.",
        "subject_new": "привлекает Покупателей путём продажи подарочных сертификатов на эти Услуги.",
        # --- §3 п.4 ---
        "workflow_old": (
            "4. Партнёр подтверждает бронирование и факт оказания Услуги через страницу "
            "активации (по коду активации)."
        ),
        "workflow_new": (
            "4. Партнёр подтверждает бронирование и факт оказания Услуги через страницу "
            "бронирования."
        ),
        # --- §4 п.3: ссылка на пункт, где описана выплата ---
        "finance_old": (
            "Уплаченные Покупателем средства удерживаются Платформой до момента оказания Услуги."
        ),
        "finance_new": (
            "Уплаченные Покупателем средства удерживаются Платформой до момента оказания Услуги "
            "(раздел 4, пункт 4)."
        ),
    },
    "en": {
        "service_old": "The chosen Service is stated in the certificate and on the activation page.",
        "service_new": "The chosen Service is stated in the certificate and on the booking page.",
        "code_old": (
            "using that code the Partner opens the activation page and confirms the booking "
            "and the fact of Service delivery."
        ),
        "code_new": (
            "using that code the Partner opens the booking page, confirms the booking date "
            "and the fact of Service delivery."
        ),
        "subject_old": "attracts Buyers through the sale of gift certificates.",
        "subject_new": "attracts Buyers by selling gift certificates for those Services.",
        "workflow_old": (
            "4. The Partner confirms the booking and the fact of Service delivery via the "
            "activation page (using the activation code)."
        ),
        "workflow_new": (
            "4. The Partner confirms the booking and the fact of Service delivery via the "
            "booking page."
        ),
        "finance_old": (
            "The amount paid by the Buyer is held by the Platform until the Service is delivered."
        ),
        "finance_new": (
            "The amount paid by the Buyer is held by the Platform until the Service is delivered "
            "(section 4, clause 4)."
        ),
    },
    "ka": {
        "service_old": "არჩეული სერვისი მითითებულია სერტიფიკატში და აქტივაციის გვერდზე.",
        "service_new": "არჩეული სერვისი მითითებულია სერტიფიკატში და დაჯავშნის გვერდზე.",
        "code_old": (
            "ამ კოდით პარტნიორი ხსნის აქტივაციის გვერდს და ადასტურებს ჯავშანს და "
            "სერვისის გაწევის ფაქტს."
        ),
        "code_new": (
            "ამ კოდით პარტნიორი ხსნის დაჯავშნის გვერდს, ადასტურებს ჯავშნის თარიღს და "
            "სერვისის გაწევის ფაქტს."
        ),
        "subject_old": "და სასაჩუქრე სერტიფიკატების გაყიდვით მყიდველების მოზიდვას.",
        "subject_new": "და ამ სერვისებზე სასაჩუქრე სერტიფიკატების გაყიდვის გზით მყიდველების მოზიდვას.",
        "workflow_old": (
            "4. პარტნიორი ადასტურებს ჯავშანს და სერვისის გაწევას აქტივაციის გვერდზე "
            "(აქტივაციის კოდით)."
        ),
        "workflow_new": (
            "4. პარტნიორი ადასტურებს ჯავშანს და სერვისის გაწევას დაჯავშნის გვერდზე."
        ),
        "finance_old": (
            "მყიდველის მიერ გადახდილი თანხა ინახება პლატფორმაზე სერვისის გაწევის მომენტამდე."
        ),
        "finance_new": (
            "მყიდველის მიერ გადახდილი თანხა ინახება პლატფორმაზე სერვისის გაწევის მომენტამდე "
            "(ნაწილი 4, პუნქტი 4)."
        ),
    },
}

_BLOCKS = ("service", "code", "subject", "workflow", "finance")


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
        ("agreements", "0037_agreement_terms_section"),
    ]

    operations = [
        migrations.RunPython(apply_forward, apply_reverse),
    ]

"""Сидинг начальных шаблонов договора (EN/RU) на основе текста из messages/{en,ru}.json.

Семантика та же, что в [apps/web/src/components/print/partner-agreement/canvas.tsx](apps/web/src/components/print/partner-agreement/canvas.tsx),
но с плейсхолдерами Django Template:
  {{ partner_name }}, {{ company_name }}, {{ commission_percent }},
  {{ date }}, {{ operator_name }}, {{ operator_email }}, {{ operator_phone }}.

После применения миграции админ сможет редактировать шаблон в Django admin'е.
"""
from django.db import migrations


EN_CONTENT = """# PARTNERSHIP AGREEMENT

**Date:** {{ date }}

## 1. Parties

Individual entrepreneur Maxim Lukyanovich (Expera), hereinafter — the "Platform",

and

**{{ partner_name }}**{% if company_name %} ({{ company_name }}){% endif %}, hereinafter — the "Partner",

have entered into this agreement as follows.

## 2. Subject of the Agreement

1. The Platform provides the opportunity to list the Partner's services in the Expera catalog and attracts clients through the sale of gift certificates.
2. The Partner provides services to clients referred through the platform.

## 3. How it works

1. The client pays for a gift certificate on the Expera platform.
2. Before activation, the client cannot see the Partner's contact details.
3. After activation, the client contacts the Partner and books the service.
4. The Partner confirms the booking and the fact of service delivery via the activation page (using the certificate code).

## 4. Financial Terms

1. The Platform retains a commission of **{{ commission_percent }}%** of the service value.
2. Payment to the Partner is made after confirmation of service delivery.
3. Payments are made regularly (e.g., once a week) for rendered services.

## 5. No-show

If the Partner confirmed a booking but the client did not show up (no-show), the service is considered rendered and the Partner receives payment.

## 6. General Terms

1. The Partner independently renders services and is responsible for their quality.
2. The Platform does not interfere in the service delivery process.
3. This agreement is non-exclusive.

## 7. Termination

Either party may terminate the partnership at any time without penalties by notifying the other party.

## 8. Acceptance

This agreement is considered accepted after the Partner confirms in writing (email / messenger) or by signing the document.

---

**Platform:** {{ operator_name }}
Email: {{ operator_email }}
Phone: {{ operator_phone }}
"""


RU_CONTENT = """# ПАРТНЁРСКОЕ СОГЛАШЕНИЕ

**Дата:** {{ date }}

## 1. Стороны

Индивидуальный предприниматель Maxim Lukyanovich (Expera), далее — «Платформа»,

и

**{{ partner_name }}**{% if company_name %} ({{ company_name }}){% endif %}, далее — «Партнёр»,

заключили настоящее соглашение о нижеследующем.

## 2. Предмет соглашения

1. Платформа предоставляет возможность размещения услуг Партнёра в каталоге Expera и привлекает клиентов через продажу подарочных сертификатов.
2. Партнёр оказывает услуги клиентам, направленным через платформу.

## 3. Порядок работы

1. Клиент оплачивает подарочный сертификат на платформе Expera.
2. До активации клиент не видит контактные данные Партнёра.
3. После активации клиент связывается с Партнёром и бронирует услугу.
4. Партнёр подтверждает бронирование и факт оказания услуги через страницу активации (по коду сертификата).

## 4. Финансовые условия

1. Платформа удерживает комиссию **{{ commission_percent }}%** от стоимости услуги.
2. Выплата Партнёру производится после подтверждения оказания услуги.
3. Выплаты производятся регулярно (например, раз в неделю) за оказанные услуги.

## 5. No-show

Если Партнёр подтвердил бронирование, но клиент не пришёл (no-show), услуга считается оказанной и Партнёр получает выплату.

## 6. Общие условия

1. Партнёр самостоятельно оказывает услуги и отвечает за их качество.
2. Платформа не вмешивается в процесс оказания услуг.
3. Соглашение не является эксклюзивным.

## 7. Расторжение

Любая из сторон может в любое время расторгнуть партнёрство без штрафов, уведомив другую сторону.

## 8. Принятие

Соглашение считается принятым после письменного подтверждения Партнёра (email / мессенджер) либо после подписания документа.

---

**Платформа:** {{ operator_name }}
Email: {{ operator_email }}
Телефон: {{ operator_phone }}
"""


KA_CONTENT = """# პარტნიორული ხელშეკრულება

**თარიღი:** {{ date }}

## 1. მხარეები

ინდივიდუალური მეწარმე Maxim Lukyanovich (Expera), შემდგომში — „პლატფორმა“,

და

**{{ partner_name }}**{% if company_name %} ({{ company_name }}){% endif %}, შემდგომში — „პარტნიორი“,

აფორმებენ წინამდებარე ხელშეკრულებას შემდეგი პირობებით.

## 2. ხელშეკრულების საგანი

1. პლატფორმა უზრუნველყოფს პარტნიორის სერვისების განთავსებას Expera-ს კატალოგში და სასაჩუქრე სერტიფიკატების გაყიდვით კლიენტების მოზიდვას.
2. პარტნიორი ეწევა მომსახურებას პლატფორმის მიერ მიწოდებულ კლიენტებს.

## 3. სამუშაო პროცესი

1. კლიენტი იხდის სასაჩუქრე სერტიფიკატის ღირებულებას Expera-ს პლატფორმაზე.
2. აქტივაციამდე კლიენტი ვერ ხედავს პარტნიორის საკონტაქტო მონაცემებს.
3. აქტივაციის შემდეგ კლიენტი უკავშირდება პარტნიორს და ჯავშნის სერვისს.
4. პარტნიორი ადასტურებს ჯავშანს და სერვისის გაწევას აქტივაციის გვერდზე (სერტიფიკატის კოდით).

## 4. ფინანსური პირობები

1. პლატფორმა იტოვებს საკომისიოს **{{ commission_percent }}%** სერვისის ღირებულებიდან.
2. პარტნიორზე გადახდა ხორციელდება სერვისის გაწევის დადასტურების შემდეგ.
3. გადახდები ხდება რეგულარულად (მაგ., კვირაში ერთხელ) გაწეული მომსახურებისთვის.

## 5. No-show

თუ პარტნიორმა დაადასტურა ჯავშანი, მაგრამ კლიენტი არ გამოცხადდა (no-show), სერვისი ითვლება გაწეულად და პარტნიორი ღებულობს გადახდას.

## 6. ზოგადი პირობები

1. პარტნიორი დამოუკიდებლად ეწევა მომსახურებას და პასუხს აგებს მის ხარისხზე.
2. პლატფორმა არ ერევა მომსახურების გაწევის პროცესში.
3. ხელშეკრულება არ არის ექსკლუზიური.

## 7. შეწყვეტა

თითოეულ მხარეს ნებისმიერ დროს შეუძლია უსასყიდლოდ შეწყვიტოს პარტნიორობა მეორე მხარის შეტყობინებით.

## 8. მიღება

ხელშეკრულება მიღებულად ითვლება პარტნიორის წერილობითი დადასტურების (email / მესენჯერი) ან დოკუმენტის ხელმოწერის შემდეგ.

---

**პლატფორმა:** {{ operator_name }}
Email: {{ operator_email }}
ტელეფონი: {{ operator_phone }}
"""


def seed_templates(apps, schema_editor):
    AgreementTemplate = apps.get_model("agreements", "AgreementTemplate")

    AgreementTemplate.objects.update_or_create(
        language="en",
        version=1,
        defaults={"content": EN_CONTENT, "is_active": True},
    )
    AgreementTemplate.objects.update_or_create(
        language="ru",
        version=1,
        defaults={"content": RU_CONTENT, "is_active": True},
    )
    AgreementTemplate.objects.update_or_create(
        language="ka",
        version=1,
        defaults={"content": KA_CONTENT, "is_active": True},
    )


def remove_templates(apps, schema_editor):
    AgreementTemplate = apps.get_model("agreements", "AgreementTemplate")
    AgreementTemplate.objects.filter(language__in=["en", "ru", "ka"], version=1).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("agreements", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_templates, reverse_code=remove_templates),
    ]

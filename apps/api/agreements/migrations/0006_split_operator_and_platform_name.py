"""Разделяет имя ИП и название платформы; пересеивает шаблоны.

1. Если у существующего OperatorProfile в `legal_name` сидит формат
   `"Имя (Бренд)"` — разносит на `legal_name="Имя"` и `platform_name="Бренд"`.
2. Перезаписывает все три активных шаблона (en/ru/ka) v1 свежими версиями
   с раздельными плейсхолдерами `{{ operator_legal_name }}`/`{{ platform_name }}`
   вместо слипшего `{{ operator_name }}`.

Существующие подписанные `PartnerAgreement.snapshot_content` и
`signed_pdf` не трогаем — они уже содержат финальный текст.
"""
from __future__ import annotations

import re

from django.db import migrations


_LEGAL_PATTERN = re.compile(r"^\s*(?P<name>.+?)\s*\((?P<brand>[^()]+)\)\s*$")


def split_operator_legal_name(apps, schema_editor):
    OperatorProfile = apps.get_model("agreements", "OperatorProfile")
    for profile in OperatorProfile.objects.all():
        match = _LEGAL_PATTERN.match(profile.legal_name or "")
        if match:
            profile.legal_name = match.group("name").strip()
            if not (profile.platform_name or "").strip():
                profile.platform_name = match.group("brand").strip()
            profile.save(update_fields=["legal_name", "platform_name"])
        elif not (profile.platform_name or "").strip():
            profile.platform_name = "Expera"
            profile.save(update_fields=["platform_name"])


def reverse_split(apps, schema_editor):
    # Сливаем обратно для отката: legal_name = "Name (Brand)" если есть оба.
    OperatorProfile = apps.get_model("agreements", "OperatorProfile")
    for profile in OperatorProfile.objects.all():
        if profile.platform_name and profile.legal_name:
            profile.legal_name = f"{profile.legal_name} ({profile.platform_name})"
            profile.save(update_fields=["legal_name"])


EN_CONTENT = """# PARTNERSHIP AGREEMENT

**Date:** {{ date }}

## 1. Parties

Individual entrepreneur **{{ operator_legal_name }}** (operating the **{{ platform_name }}** platform), hereinafter — the "Platform",

and

**{{ partner_name }}**{% if company_name %} ({{ company_name }}){% endif %}, hereinafter — the "Partner",

have entered into this agreement as follows.

## 2. Subject of the Agreement

1. The Platform provides the opportunity to list the Partner's services in the {{ platform_name }} catalog and attracts clients through the sale of gift certificates.
2. The Partner provides services to clients referred through the platform.

## 3. How it works

1. The client pays for a gift certificate on the {{ platform_name }} platform.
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

**Platform:** {{ platform_name }}
**Operator:** {{ operator_legal_name }}
Email: {{ operator_email }}
Phone: {{ operator_phone }}
"""


RU_CONTENT = """# ПАРТНЁРСКОЕ СОГЛАШЕНИЕ

**Дата:** {{ date }}

## 1. Стороны

Индивидуальный предприниматель **{{ operator_legal_name }}** (оператор платформы **{{ platform_name }}**), далее — «Платформа»,

и

**{{ partner_name }}**{% if company_name %} ({{ company_name }}){% endif %}, далее — «Партнёр»,

заключили настоящее соглашение о нижеследующем.

## 2. Предмет соглашения

1. Платформа предоставляет возможность размещения услуг Партнёра в каталоге {{ platform_name }} и привлекает клиентов через продажу подарочных сертификатов.
2. Партнёр оказывает услуги клиентам, направленным через платформу.

## 3. Порядок работы

1. Клиент оплачивает подарочный сертификат на платформе {{ platform_name }}.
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

**Платформа:** {{ platform_name }}
**Оператор:** {{ operator_legal_name }}
Email: {{ operator_email }}
Телефон: {{ operator_phone }}
"""


KA_CONTENT = """# პარტნიორული ხელშეკრულება

**თარიღი:** {{ date }}

## 1. მხარეები

ინდივიდუალური მეწარმე **{{ operator_legal_name }}** (პლატფორმა **{{ platform_name }}**-ის ოპერატორი), შემდგომში — „პლატფორმა“,

და

**{{ partner_name }}**{% if company_name %} ({{ company_name }}){% endif %}, შემდგომში — „პარტნიორი“,

აფორმებენ წინამდებარე ხელშეკრულებას შემდეგი პირობებით.

## 2. ხელშეკრულების საგანი

1. პლატფორმა უზრუნველყოფს პარტნიორის სერვისების განთავსებას {{ platform_name }}-ის კატალოგში და სასაჩუქრე სერტიფიკატების გაყიდვით კლიენტების მოზიდვას.
2. პარტნიორი ეწევა მომსახურებას პლატფორმის მიერ მიწოდებულ კლიენტებს.

## 3. სამუშაო პროცესი

1. კლიენტი იხდის სასაჩუქრე სერტიფიკატის ღირებულებას {{ platform_name }}-ის პლატფორმაზე.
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

**პლატფორმა:** {{ platform_name }}
**ოპერატორი:** {{ operator_legal_name }}
Email: {{ operator_email }}
ტელეფონი: {{ operator_phone }}
"""


_TEMPLATES = {
    "en": EN_CONTENT,
    "ru": RU_CONTENT,
    "ka": KA_CONTENT,
}


def reseed_templates(apps, schema_editor):
    AgreementTemplate = apps.get_model("agreements", "AgreementTemplate")
    for language, content in _TEMPLATES.items():
        AgreementTemplate.objects.update_or_create(
            language=language,
            version=1,
            defaults={"content": content, "is_active": True},
        )


def noop_reverse_templates(apps, schema_editor):
    # При откате возвращаемся к слипшему {{ operator_name }} — но это тривиально:
    # достаточно отменить миграцию 0002/0004, в которых старый текст. Здесь noop.
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("agreements", "0005_operatorprofile_platform_name_and_more"),
    ]

    operations = [
        migrations.RunPython(split_operator_legal_name, reverse_code=reverse_split),
        migrations.RunPython(reseed_templates, reverse_code=noop_reverse_templates),
    ]

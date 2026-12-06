from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone

from certificates.models import Certificate
from certificates.variant_summary import variant_parts, variant_snapshot
from certificates.pdf import (
    _format_date_locale,
    _pick_i18n,
    _safe_locale,
    build_brand_logo_png_data_url,
    format_gel_amount,
)


# Локали, поддержанные шаблоном инвойса.
INVOICE_LOCALES = {"ru", "en", "ka"}


# Fallback — нейтральный английский, если профиль ещё не заполнен (dev/тесты).
OPERATOR_FALLBACK_NAME = "Maxim Lukyanovich"

# Организационно-правовая форма: в профиле хранится ФИО, форму проставляет
# документ (в §1 договора она литерал шаблона, здесь — локализованная строка).
_ENTITY_FORM_BY_LOCALE = {
    "ru": "ИП",
    "en": "Individual Entrepreneur",
    "ka": "ინდივიდუალური მეწარმე",
}


def _operator_info(locale: str) -> dict[str, str]:
    """Реквизиты оператора для инвойса.

    Источник — `agreements.OperatorProfile` (админка), тот же, что и у
    партнёрского договора: раньше инвойс читал `LEGAL_*` из env, и одни и те же
    реквизиты жили в двух местах внутри одного процесса.

    Имя и адрес локализованы через modeltranslation; при пустом переводе
    откатываемся на общее значение поля.
    """
    from agreements.models import OperatorProfile

    profile = OperatorProfile.get_solo()

    localized_name = (
        getattr(profile, f"legal_name_{locale}", "") or profile.legal_name or OPERATOR_FALLBACK_NAME
    ).strip()
    entity_form = _ENTITY_FORM_BY_LOCALE.get(locale, _ENTITY_FORM_BY_LOCALE["en"])

    return {
        "name": f"{entity_form} {localized_name}".strip(),
        "address": (getattr(profile, f"address_{locale}", "") or profile.address or "").strip(),
        "tax_id": (profile.tax_id or "").strip(),
        # Не `profile.email` — там партнёрский адрес; в инвойсе нужен общий
        # контакт оператора, он же на сайте.
        "email": os.getenv("CONTACT_ADMIN_EMAIL") or "admin@expera.ge",
    }


def get_invoice_texts(locale: str) -> dict[str, str]:
    safe_locale = _safe_locale(locale) if locale in INVOICE_LOCALES else "ru"

    texts: dict[str, dict[str, str]] = {
        "ru": {
            "title": "Инвойс об оплате",
            "invoice_no_label": "Номер инвойса",
            "invoice_date_label": "Дата",
            "buyer_section": "Покупатель",
            "buyer_email_label": "Email",
            "seller_section": "Продавец (поставщик услуги)",
            "operator_section": "Получатель платежа (агент Партнёра)",
            "operator_name_label": "Оператор",
            "operator_address_label": "Адрес",
            "operator_tax_id_label": "Идентификационный номер",
            "operator_email_label": "Email",
            "items_section": "Описание",
            "item_description_label": "Наименование",
            "item_amount_label": "Сумма",
            "people_count_suffix": "на {count} чел.",
            "voucher_type_note": "Подарочный ваучер: одноразовый, на фиксированную услугу.",
            "total_label": "Итого к оплате",
            "currency_suffix": "GEL",
            "payment_note": (
                "Оплата произведена через эквайринговый сервис банка. "
                "Средства получены Оператором ({operator_name}), действующим как коммерческий агент Партнёра."
            ),
            "no_cash_note": (
                "Ваучер не является денежным средством, кошельком или балансом. "
                "Не подлежит обналичиванию, частичному использованию или обмену на деньги."
            ),
            "footer_note": (
                "Документ сформирован автоматически и не требует подписи и печати. "
                "По вопросам возврата см. /refund или support@expera.ge."
            ),
        },
        "en": {
            "title": "Payment Invoice",
            "invoice_no_label": "Invoice number",
            "invoice_date_label": "Date",
            "buyer_section": "Buyer",
            "buyer_email_label": "Email",
            "seller_section": "Seller (service provider)",
            "operator_section": "Payee (Partner's agent)",
            "operator_name_label": "Operator",
            "operator_address_label": "Address",
            "operator_tax_id_label": "Identification number",
            "operator_email_label": "Email",
            "items_section": "Description",
            "item_description_label": "Item",
            "item_amount_label": "Amount",
            "people_count_suffix": "for {count} people",
            "voucher_type_note": "Gift voucher: single-use, for a fixed service.",
            "total_label": "Total",
            "currency_suffix": "GEL",
            "payment_note": (
                "Payment processed via the bank acquiring service. "
                "Funds received by the Operator ({operator_name}) acting as the Partner's commercial agent."
            ),
            "no_cash_note": (
                "The voucher is not money, a wallet or a balance. "
                "It cannot be cashed out, partially redeemed or exchanged for cash."
            ),
            "footer_note": (
                "This document is generated automatically and requires no signature or stamp. "
                "For refund questions see /refund or email support@expera.ge."
            ),
        },
        "ka": {
            "title": "გადახდის ინვოისი",
            "invoice_no_label": "ინვოისის ნომერი",
            "invoice_date_label": "თარიღი",
            "buyer_section": "მყიდველი",
            "buyer_email_label": "ელფოსტა",
            "seller_section": "გამყიდველი (მომსახურების მიმწოდებელი)",
            "operator_section": "თანხის მიმღები (პარტნიორის აგენტი)",
            "operator_name_label": "ოპერატორი",
            "operator_address_label": "მისამართი",
            "operator_tax_id_label": "საიდენტიფიკაციო ნომერი",
            "operator_email_label": "ელფოსტა",
            "items_section": "აღწერა",
            "item_description_label": "დასახელება",
            "item_amount_label": "თანხა",
            "people_count_suffix": "{count} პირისთვის",
            "voucher_type_note": "საჩუქრის ვაუჩერი: ერთჯერადი, ფიქსირებულ მომსახურებაზე.",
            "total_label": "გადასახდელი ჯამი",
            "currency_suffix": "GEL",
            "payment_note": (
                "გადახდა შესრულდა ბანკის ეკვაირინგ-სერვისის მეშვეობით. "
                "თანხა მიიღო ოპერატორმა ({operator_name}), რომელიც მოქმედებს პარტნიორის კომერციული აგენტის სახით."
            ),
            "no_cash_note": (
                "ვაუჩერი არ წარმოადგენს ფულს, საფულეს ან ბალანსს. "
                "არ ექვემდებარება განაღდებას, ნაწილობრივ გამოყენებას ან ფულზე გაცვლას."
            ),
            "footer_note": (
                "დოკუმენტი შექმნილია ავტომატურად და ხელმოწერას ან ბეჭედს არ საჭიროებს. "
                "დაბრუნების შესახებ: /refund ან support@expera.ge."
            ),
        },
    }

    return texts[safe_locale]


def _pick_experience_title(certificate: Certificate, locale: str) -> str:
    """Название услуги: snapshot selected > gifted > fallback на live-связь."""
    safe_locale = _safe_locale(locale)

    selected_i18n = getattr(certificate, "selected_experience_title_i18n", None)
    gifted_i18n = getattr(certificate, "gifted_experience_title_i18n", None)

    title = _pick_i18n(selected_i18n, safe_locale) or _pick_i18n(gifted_i18n, safe_locale)
    if title:
        return title

    if certificate.gifted_experience:
        return (
            getattr(certificate.gifted_experience, f"title_{safe_locale}", "")
            or certificate.gifted_experience.title
        )

    return ""


def _pick_seller_name(certificate: Certificate) -> str:
    """Продавец (партнёр) для инвойса: snapshot > fallback на live-связь.

    Приоритет: snapshot `partner_legal_name` > `partner_name` > живой
    `gifted_experience.partner.legal_display_name`. Пусто для partnerless.
    """
    snapshot = (
        (getattr(certificate, "partner_legal_name", "") or "").strip()
        or (getattr(certificate, "partner_name", "") or "").strip()
    )
    if snapshot:
        return snapshot

    experience = getattr(certificate, "gifted_experience", None)
    partner = getattr(experience, "partner", None) if experience else None
    if partner is not None:
        return partner.legal_display_name

    return ""


def _pick_seller_tax_id(certificate: Certificate) -> str:
    """Идентификационный номер продавца (партнёра): snapshot > живая связь."""

    snapshot = (getattr(certificate, "partner_tax_id", "") or "").strip()
    if snapshot:
        return snapshot

    experience = getattr(certificate, "gifted_experience", None)
    partner = getattr(experience, "partner", None) if experience else None
    if partner is not None:
        return (partner.tax_id or "").strip()

    return ""


def _pick_person_count(certificate: Certificate) -> int:
    person_count = (
        getattr(certificate, "selected_experience_person_count", None)
        or getattr(certificate, "gifted_experience_person_count", None)
        or 1
    )
    try:
        return max(1, int(person_count))
    except (TypeError, ValueError):
        return 1


@dataclass(frozen=True)
class InvoicePdfContext:
    locale: str
    brand_logo_data_url: str

    invoice_number: str
    invoice_date: str

    buyer_email: str
    seller_name: str
    seller_tax_id: str
    operator_name: str
    operator_address: str
    operator_tax_id: str
    operator_email: str

    item_description: str
    people_count_suffix: str
    variant_suffix: str
    voucher_type_note: str
    total_amount: str
    currency_suffix: str

    payment_note: str
    no_cash_note: str
    footer_note: str

    texts: dict[str, str]


def build_invoice_pdf_context(certificate: Certificate, locale: str) -> InvoicePdfContext:
    safe_locale = _safe_locale(locale, fallback=_safe_locale(getattr(certificate, "locale", None) or "ru"))
    texts = get_invoice_texts(safe_locale)
    operator = _operator_info(safe_locale)

    invoice_number = certificate.short_code or str(certificate.public_id)
    invoice_date = _format_date_locale(timezone.localtime(certificate.created_at), safe_locale)

    experience_title = _pick_experience_title(certificate, safe_locale)
    people_count = _pick_person_count(certificate)
    people_count_suffix = (
        texts["people_count_suffix"].format(count=people_count) if people_count > 1 else ""
    )

    # Инвойс описывает купленное, а не услугу вообще: продолжительность и формат
    # берём из снапшота комбинации.
    snapshot = variant_snapshot(certificate, use_selected=False)
    variant_suffix = " · ".join(variant_parts(snapshot, safe_locale))

    return InvoicePdfContext(
        locale=safe_locale,
        brand_logo_data_url=build_brand_logo_png_data_url(),
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        buyer_email=(certificate.buyer_email or "").strip(),
        seller_name=_pick_seller_name(certificate),
        seller_tax_id=_pick_seller_tax_id(certificate),
        operator_name=operator["name"],
        operator_address=operator["address"],
        operator_tax_id=operator["tax_id"],
        operator_email=operator["email"],
        item_description=experience_title or texts["items_section"],
        people_count_suffix=people_count_suffix,
        variant_suffix=variant_suffix,
        voucher_type_note=texts["voucher_type_note"],
        total_amount=format_gel_amount(str(certificate.initial_amount_gel), safe_locale),
        currency_suffix=texts["currency_suffix"],
        payment_note=texts["payment_note"].format(operator_name=operator["name"]),
        no_cash_note=texts["no_cash_note"],
        footer_note=texts["footer_note"],
        texts=texts,
    )


def render_purchase_invoice_pdf(*, certificate: Certificate, locale: str, base_url: str | None = None) -> bytes:
    """Рендерит PDF-инвойс о покупке сертификата (отдельный документ к письму покупателю)."""

    context = build_invoice_pdf_context(certificate, locale)

    html = render_to_string(
        "certificates/pdf/invoice.html",
        {"ctx": context},
    )

    try:
        from weasyprint import HTML
        from weasyprint.urls import default_url_fetcher
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(
            "WeasyPrint is not available. Ensure system deps are installed and weasyprint is in requirements."
        ) from exc

    resolved_base_url = base_url or getattr(settings, "PUBLIC_WEB_BASE_URL", "http://localhost:3000")

    def safe_url_fetcher(url: str) -> dict[str, Any]:
        try:
            return default_url_fetcher(url)
        except Exception:
            from certificates.pdf import _transparent_png_bytes  # локальный импорт, чтобы не тянуть WeasyPrint всегда

            return {
                "string": _transparent_png_bytes(),
                "mime_type": "image/png",
            }

    return HTML(string=html, base_url=resolved_base_url, url_fetcher=safe_url_fetcher).write_pdf()

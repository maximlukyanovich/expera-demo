"""Генерация PDF партнёрского договора.

Поток:
  1. `render_agreement_markdown(template, context)` — подставляет плейсхолдеры
     ({{ partner_name }}, {{ commission_percent }} и т.п.) в markdown-шаблон.
  2. Markdown -> HTML через библиотеку `markdown`.
  3. HTML вкладывается в `agreements/pdf/agreement.html` (A4 layout с подписями).
  4. WeasyPrint -> PDF bytes.

Подписи (партнёра и оператора) передаются как data-URL изображений или
file:// ссылки и вставляются в HTML-шаблон.
"""
from __future__ import annotations

import base64
from dataclasses import dataclass
from html import escape as html_escape
from typing import Any

import markdown as markdown_lib
from django.conf import settings
from django.template import Context, Template
from django.template.loader import render_to_string
from django.utils import timezone

from .models import AgreementTemplate, OperatorProfile, PartnerAgreement


# Прозрачный 1x1 PNG — fallback для подписей.
_TRANSPARENT_PNG_BYTES = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
    "890000000a49444154789c63000100000500010d0a2db40000000049454e44ae426082"
)


def _transparent_png_data_url() -> str:
    return "data:image/png;base64," + base64.b64encode(_TRANSPARENT_PNG_BYTES).decode("ascii")


def _file_to_data_url(file_field) -> str | None:
    """Читает файл (ImageField) и возвращает data-URL, либо None если недоступен."""
    if not file_field:
        return None
    try:
        with file_field.open("rb") as fh:
            data = fh.read()
    except Exception:
        return None
    if not data:
        return None
    # Угадываем mime-type по расширению.
    name = getattr(file_field, "name", "") or ""
    if name.lower().endswith(".jpg") or name.lower().endswith(".jpeg"):
        mime = "image/jpeg"
    elif name.lower().endswith(".gif"):
        mime = "image/gif"
    elif name.lower().endswith(".webp"):
        mime = "image/webp"
    else:
        mime = "image/png"
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def _base64_png_to_data_url(base64_string: str) -> str:
    """Принимает base64 (с префиксом data:image/...; или без) и возвращает data:image/png;base64,..."""
    cleaned = (base64_string or "").strip()
    if not cleaned:
        return _transparent_png_data_url()
    if cleaned.startswith("data:"):
        return cleaned
    return f"data:image/png;base64,{cleaned}"


def _ru_plural(n: int, forms: tuple[str, str, str]) -> str:
    """Русское склонение по числу. forms = (1, 2-4, 5-20)."""
    n = abs(n)
    if n % 100 in (11, 12, 13, 14):
        return forms[2]
    n %= 10
    if n == 1:
        return forms[0]
    if 2 <= n <= 4:
        return forms[1]
    return forms[2]


def format_term_label(months: int, locale: str) -> str:
    """Форматирует срок действия договора по языку шаблона.

    12 → «1 год / 1 year / 1 წელი»
    24 → «2 года / 2 years / 2 წელი»
    18 → «18 месяцев / 18 months / 18 თვე»
    """
    months = max(0, int(months or 0))
    if months and months % 12 == 0:
        years = months // 12
        if locale == "ru":
            return f"{years} {_ru_plural(years, ('год', 'года', 'лет'))}"
        if locale == "ka":
            return f"{years} წელი"
        return f"{years} year" if years == 1 else f"{years} years"
    if locale == "ru":
        return f"{months} {_ru_plural(months, ('месяц', 'месяца', 'месяцев'))}"
    if locale == "ka":
        return f"{months} თვე"
    return f"{months} month" if months == 1 else f"{months} months"


def format_notice_label(days: int | None, locale: str) -> str:
    """Форматирует срок уведомления в днях. Для 0/None возвращает пустую строку.

    Поле опциональное — если оператор не задал, в шаблоне остаётся
    только формулировка «заранее», без конкретного числа дней.
    """
    if not days:
        return ""
    days = max(0, int(days))
    if locale == "ru":
        return f"{days} {_ru_plural(days, ('день', 'дня', 'дней'))}"
    if locale == "ka":
        return f"{days} დღე"
    return f"{days} day" if days == 1 else f"{days} days"


def render_agreement_markdown(
    template: AgreementTemplate,
    *,
    partner_name: str,
    company_name: str,
    commission_percent: str,
    date_str: str,
    operator: OperatorProfile,
    term_months: int | None = None,
    notice_period_days: int | None = None,
    city: str = "",
    partner_position: str = "",
    partner_legal_name: str = "",
    partner_tax_id: str = "",
) -> str:
    """Рендерит markdown-контент шаблона через Django Template engine с плейсхолдерами.

    Доступные плейсхолдеры:
      {{ partner_legal_name }} — сторона договора (юр. наименование / ФИО ИП),
      {{ partner_tax_id }} — идентификационный номер партнёра,
      {{ partner_name }} — имя подписанта (пусто, если подписывает сам партнёр),
      {{ partner_position }}, {{ company_name }}, {{ commission_percent }}, {{ date }},
      {{ operator_legal_name }}, {{ platform_name }},
      {{ operator_email }}, {{ operator_phone }},
      {{ operator_tax_id }}, {{ operator_address }},
      {{ term_label }} — срок действия договора (форматируется автоматически по языку),
      {{ notice_period_label }} — срок уведомления о расторжении,
      {{ operator_name }} — legacy alias = "<legal_name> (<platform_name>)".

    `partner_name` уходит в контекст как есть: пустое значение гасит условный блок
    «в лице …» в разделе «Стороны». Подстановка юр. наименования вместо подписанта
    нужна только для блока подписей — она живёт в `build_agreement_pdf_context`.
    """
    locale = template.language if template.language in {"en", "ru", "ka"} else "en"
    legal_name = operator.localized("legal_name", locale)
    platform_name_str = (operator.platform_name or "").strip()
    legacy_combined = (
        f"{legal_name} ({platform_name_str})" if legal_name and platform_name_str else (legal_name or platform_name_str)
    )
    # Срок: если на инстансе агрэмента не задан (None) — fallback на оператора.
    # Notice period: специально НЕ fallback'им — если партнёр-агрэмент явно
    # обнулил это поле в админке, в тексте остаётся только формулировка
    # «заранее», без конкретного числа дней.
    months_value = term_months if term_months is not None else operator.agreement_term_months
    term_label = format_term_label(months_value, locale)
    notice_label = format_notice_label(notice_period_days, locale)
    ctx = Context({
        "partner_legal_name": partner_legal_name or "",
        "partner_tax_id": (partner_tax_id or "").strip(),
        "partner_name": partner_name or "",
        "company_name": company_name or "",
        "commission_percent": commission_percent or "",
        "date": date_str,
        "city": (city or "").strip(),
        "partner_position": (partner_position or "").strip(),
        "operator_legal_name": legal_name,
        "platform_name": platform_name_str,
        "operator_email": operator.email or "",
        "operator_phone": operator.phone or "",
        "operator_tax_id": (operator.tax_id or "").strip(),
        "operator_address": operator.localized("address", locale),
        "term_label": term_label,
        "notice_period_label": notice_label,
        "operator_name": legacy_combined,
    })
    return Template(template.content).render(ctx)


def markdown_to_html(text: str) -> str:
    """Конвертирует markdown в HTML с базовыми расширениями."""
    return markdown_lib.markdown(
        text,
        extensions=["extra", "sane_lists"],
        output_format="html5",
    )


def _inject_header_after_h1(body_html: str, *, city: str, date_str: str) -> str:
    """Вставляет шапку «город — дата» сразу после первого `</h1>` в body_html.

    Шапка живёт в потоке документа сразу под заголовком договора. Если h1 в
    тексте нет — кладём в самое начало (худший случай: страница без
    заголовка, но шапка всё равно стоит сверху).
    """
    safe_city = html_escape((city or "").strip())
    safe_date = html_escape((date_str or "").strip())
    header = (
        '<div class="agreement-header">'
        f'<span class="city">{safe_city}</span>'
        f'<span class="date">{safe_date}</span>'
        '</div>'
    )
    if "</h1>" in body_html:
        return body_html.replace("</h1>", "</h1>" + header, 1)
    return header + body_html


@dataclass(frozen=True)
class AgreementPdfContext:
    body_html: str
    title: str
    partner_label: str
    platform_label: str
    signature_label: str
    tax_id_label: str
    partner_legal_name: str
    partner_tax_id: str
    # Имя подписанта для блока подписей: пустое, если подписывает сам партнёр
    # (тогда над подписью стоит только юр. наименование, без дублирования строки).
    partner_signatory: str
    partner_name: str
    partner_company: str
    partner_position: str
    operator_legal_name: str
    platform_name: str
    operator_tax_id: str
    partner_signature_data_url: str
    operator_signature_data_url: str
    signed_at_text: str
    locale: str
    # Шапка под заголовком: «город — дата» (через space-between).
    # Если city пуст, левая ячейка пустая, дата уезжает вправо.
    header_city: str
    header_date: str


def _localized_labels(locale: str) -> dict[str, str]:
    if locale == "ru":
        return {
            "partner_label": "Партнёр:",
            "platform_label": "Платформа:",
            "signature_label": "Подпись:",
            "tax_id_label": "Идентификационный номер",
        }
    if locale == "ka":
        return {
            "partner_label": "პარტნიორი:",
            "platform_label": "პლატფორმა:",
            "signature_label": "ხელმოწერა:",
            "tax_id_label": "საიდენტიფიკაციო ნომერი",
        }
    return {
        "partner_label": "Partner:",
        "platform_label": "Platform:",
        "signature_label": "Signature:",
        "tax_id_label": "Identification number",
    }


def build_agreement_pdf_context(
    *,
    template: AgreementTemplate,
    partner_name: str,
    company_name: str,  # ← попадает в context как `partner_company`
    email: str,  # noqa: ARG001 — email сейчас не показываем в PDF
    commission_percent: str,
    operator: OperatorProfile,
    partner_signature_base64: str | None,
    signed_at=None,
    term_months: int | None = None,
    notice_period_days: int | None = None,
    city: str = "",
    partner_position: str = "",
    partner_legal_name: str = "",
    partner_tax_id: str = "",
) -> AgreementPdfContext:
    locale = template.language
    when = signed_at or timezone.now()
    # dd.mm.yyyy — численный формат, единый для всех локалей (как в сертификатах).
    date_str = when.strftime("%d.%m.%Y")

    rendered_md = render_agreement_markdown(
        template,
        partner_name=partner_name,
        company_name=company_name,
        commission_percent=commission_percent,
        date_str=date_str,
        operator=operator,
        term_months=term_months,
        notice_period_days=notice_period_days,
        city=city,
        partner_position=partner_position,
        partner_legal_name=partner_legal_name,
        partner_tax_id=partner_tax_id,
    )
    body_html = _inject_header_after_h1(
        markdown_to_html(rendered_md),
        city=city,
        date_str=date_str,
    )

    partner_sig_url = (
        _base64_png_to_data_url(partner_signature_base64)
        if partner_signature_base64
        else _transparent_png_data_url()
    )
    operator_sig_url = _file_to_data_url(getattr(operator, "signature", None)) or _transparent_png_data_url()

    # Сторона договора в блоке подписей — юр. наименование; имя подписанта показываем
    # отдельной строкой, только если оно задано и не повторяет сторону (случай ИП).
    legal_display = (
        (partner_legal_name or "").strip()
        or (company_name or "").strip()
        or (partner_name or "").strip()
    )
    signatory = (partner_name or "").strip()
    if signatory == legal_display:
        signatory = ""
    signer_display = signatory or legal_display

    when_text = when.strftime("%d.%m.%Y %H:%M") + " UTC"
    if locale == "ru":
        signed_at_text = f"Подписано электронно: {signer_display or '—'}, {when_text}"
        title = "Партнёрское соглашение"
    elif locale == "ka":
        signed_at_text = f"ელექტრონულად ხელმოწერილი: {signer_display or '—'}, {when_text}"
        title = "პარტნიორული ხელშეკრულება"
    else:
        signed_at_text = f"Signed electronically by {signer_display or '—'} on {when_text}"
        title = "Partnership Agreement"

    labels = _localized_labels(locale)

    return AgreementPdfContext(
        body_html=body_html,
        title=title,
        partner_label=labels["partner_label"],
        platform_label=labels["platform_label"],
        signature_label=labels["signature_label"],
        tax_id_label=labels["tax_id_label"],
        partner_legal_name=legal_display,
        partner_tax_id=(partner_tax_id or "").strip(),
        partner_signatory=signatory,
        partner_name=partner_name or "",
        partner_company=(company_name or "").strip(),
        partner_position=(partner_position or "").strip(),
        operator_legal_name=operator.localized("legal_name", locale),
        platform_name=operator.platform_name or "",
        operator_tax_id=(operator.tax_id or "").strip(),
        partner_signature_data_url=partner_sig_url,
        operator_signature_data_url=operator_sig_url,
        signed_at_text=signed_at_text,
        locale=locale,
        header_city=(city or "").strip(),
        header_date=date_str,
    )


def render_agreement_pdf(
    *,
    template: AgreementTemplate,
    partner_name: str,
    company_name: str,
    email: str = "",
    commission_percent: str,
    operator: OperatorProfile | None = None,
    partner_signature_base64: str | None = None,
    signed_at=None,
    term_months: int | None = None,
    notice_period_days: int | None = None,
    city: str = "",
    partner_position: str = "",
    partner_legal_name: str = "",
    partner_tax_id: str = "",
) -> bytes:
    """Рендерит PDF договора и возвращает байты."""
    operator = operator or OperatorProfile.get_solo()

    ctx = build_agreement_pdf_context(
        template=template,
        partner_name=partner_name,
        company_name=company_name,
        email=email,
        commission_percent=commission_percent,
        operator=operator,
        partner_signature_base64=partner_signature_base64,
        signed_at=signed_at,
        term_months=term_months,
        notice_period_days=notice_period_days,
        city=city,
        partner_position=partner_position,
        partner_legal_name=partner_legal_name,
        partner_tax_id=partner_tax_id,
    )

    html = render_to_string("agreements/pdf/agreement.html", {"ctx": ctx})

    try:
        from weasyprint import HTML
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(
            "WeasyPrint is not available. Ensure system deps installed and weasyprint in requirements."
        ) from exc

    base_url = getattr(settings, "PUBLIC_WEB_BASE_URL", "http://localhost:3000")
    return HTML(string=html, base_url=base_url).write_pdf()


def render_pdf_for_agreement(agreement: PartnerAgreement, *, signature_base64: str | None = None) -> bytes:
    """Утилита: рендерит PDF для конкретного PartnerAgreement (использует EN-шаблон)."""
    template = agreement.template_en
    return render_agreement_pdf(
        template=template,
        partner_name=agreement.signed_partner_name or agreement.partner_name,
        company_name=agreement.signed_company_name or agreement.company_name,
        email=agreement.signed_email or agreement.email,
        commission_percent=agreement.commission_percent,
        partner_signature_base64=signature_base64,
        signed_at=agreement.signed_at,
        term_months=agreement.term_months,
        notice_period_days=agreement.notice_period_days,
        city=agreement.city.title if agreement.city else "",
        partner_position=agreement.signed_partner_position or agreement.partner_position,
        partner_legal_name=agreement.signed_partner_legal_name or agreement.partner_legal_name,
        partner_tax_id=agreement.signed_partner_tax_id or agreement.partner_tax_id,
    )

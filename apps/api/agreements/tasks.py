"""Celery-таски для партнёрских соглашений."""
from __future__ import annotations

import logging
import os

from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone

from .models import AgreementEventLog, PartnerAgreement, OperatorProfile, pretty_pdf_filename


logger = logging.getLogger(__name__)


# Локали, которые поддерживают наш email-стек.
EMAIL_LOCALES = {"ru", "en", "ka"}

# Дефолтные шаблоны письма с подписанным договором — fallback на случай,
# если в БД (EmailTemplate) нет записи или она пустая. По одной записи
# на пару (kind, locale). Плейсхолдеры через `format_map` (silent fallback).
_AGREEMENT_EMAIL_DEFAULTS: dict[str, dict[str, str]] = {
    "en": {
        "subject": "Your signed partnership agreement — {platform_name}",
        "body": (
            "Hello {name},\n"
            "\n"
            "Please find attached your signed partnership agreement with {platform_name}.\n"
            "Signed on: {date}\n"
            "Operator: {operator_legal_name}\n"
            "\n"
            "If you have any questions, contact us: partners@expera.ge.\n"
            "\n"
            "Best regards,\n"
            "{platform_name} Team"
        ),
    },
    "ru": {
        "subject": "Подписанный договор о сотрудничестве — {platform_name}",
        "body": (
            "Здравствуйте, {name}!\n"
            "\n"
            "Во вложении — подписанный договор о сотрудничестве с платформой {platform_name}.\n"
            "Дата подписания: {date}\n"
            "Со стороны платформы: {operator_legal_name}\n"
            "\n"
            "Если у вас будут вопросы, напишите нам: partners@expera.ge.\n"
            "\n"
            "С уважением,\n"
            "Команда {platform_name}"
        ),
    },
    "ka": {
        "subject": "ხელმოწერილი პარტნიორული ხელშეკრულება — {platform_name}",
        "body": (
            "გამარჯობა, {name}!\n"
            "\n"
            "დანართში — {platform_name}-სთან ხელმოწერილი პარტნიორული ხელშეკრულება.\n"
            "ხელმოწერის თარიღი: {date}\n"
            "პლატფორმის მხრიდან: {operator_legal_name}\n"
            "\n"
            "კითხვების შემთხვევაში დაგვიკავშირდით: partners@expera.ge.\n"
            "\n"
            "პატივისცემით,\n"
            "{platform_name}-ს გუნდი"
        ),
    },
}


class _SafeFormatDict(dict):
    """Отсутствующий ключ → пустая строка (как в certificates/tasks.py)."""

    def __missing__(self, key: str) -> str:
        return ""


def _redact_email(value: str) -> str:
    safe = (value or "").strip()
    if not safe or "@" not in safe:
        return ""
    _, domain = safe.split("@", 1)
    return f"***@{domain.strip().lower()}"


def _render_agreement_email(*, locale: str, context: dict[str, str]) -> dict[str, str]:
    """Рендерит письмо: override из админки (EmailTemplate) → дефолт из кода."""
    safe_locale = locale if locale in EMAIL_LOCALES else "en"
    defaults = _AGREEMENT_EMAIL_DEFAULTS[safe_locale]

    subject_tpl = defaults["subject"]
    body_tpl = defaults["body"]

    # Импорт здесь, чтобы избежать циклов на старте Celery.
    try:
        from certificates.models import EmailTemplate
        row = (
            EmailTemplate.objects
            .filter(kind="partner_agreement_signed", locale=safe_locale)
            .values_list("subject", "body")
            .first()
        )
    except Exception:
        logger.exception(
            "render_agreement_email: failed to read EmailTemplate, falling back to defaults (locale=%s)",
            safe_locale,
        )
        row = None

    if row is not None:
        db_subject, db_body = row
        if (db_subject or "").strip():
            subject_tpl = db_subject
        if (db_body or "").strip():
            body_tpl = db_body

    safe_context = _SafeFormatDict(context)
    return {
        "subject": subject_tpl.format_map(safe_context),
        "body": body_tpl.format_map(safe_context),
    }


def _resolve_email_locale(agreement: PartnerAgreement) -> str:
    """Угадываем локаль письма по полю signed_email/email — fallback EN.

    На страничке подписания партнёр сам видит EN/RU/KA, но письмо
    должно быть в его удобной локали; пока используем EN как нейтральный
    дефолт (admin может переопределить через EmailTemplate).
    """
    # MVP: просто берём язык активного EN-шаблона договора (всегда EN).
    # Позже можно добавить поле `preferred_locale` в инстанс.
    return "en"


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_jitter=True, max_retries=5)
def send_signed_agreement_email(self, agreement_id: str) -> None:
    """Отправляет подписанный PDF на email партнёра."""
    agreement = PartnerAgreement.objects.filter(pk=agreement_id).first()
    if agreement is None:
        logger.warning("send_signed_agreement_email: not found id=%s", agreement_id)
        return

    if not agreement.is_signed or not agreement.signed_pdf:
        logger.warning("send_signed_agreement_email: not signed id=%s", agreement_id)
        return

    recipient = (agreement.signed_email or "").strip()
    admin_email = (os.getenv("CONTACT_ADMIN_EMAIL") or "").strip()

    if not recipient and not admin_email:
        # Никому отправлять — ни партнёру, ни оператору в архив.
        logger.info("send_signed_agreement_email: no recipient or admin id=%s", agreement_id)
        return

    operator = OperatorProfile.get_solo()
    locale = _resolve_email_locale(agreement)
    # Имя подписанта опционально (у ИП его нет) — тогда обращаемся по стороне договора.
    name = (
        agreement.signed_partner_name
        or agreement.partner_name
        or agreement.signed_partner_legal_name
        or agreement.partner_legal_name
        or ""
    ).strip() or "Partner"
    date_str = (agreement.signed_at or timezone.now()).strftime("%d.%m.%Y")

    legal_name = operator.localized("legal_name", locale)
    platform_name = (operator.platform_name or "").strip() or "Expera"
    legacy_combined = (
        f"{legal_name} ({platform_name})" if legal_name and platform_name else (legal_name or platform_name)
    )
    context = {
        "name": name,
        "company": agreement.signed_company_name or agreement.company_name or "",
        "date": date_str,
        "operator_legal_name": legal_name,
        "platform_name": platform_name,
        # legacy alias — для шаблонов, в которых ещё используется {operator_name}.
        "operator_name": legacy_combined,
    }
    rendered = _render_agreement_email(locale=locale, context=context)

    try:
        with agreement.signed_pdf.open("rb") as fh:
            pdf_bytes = fh.read()
    except Exception:
        logger.exception("send_signed_agreement_email: cannot read pdf id=%s", agreement_id)
        raise

    # Если у партнёра задан email — отправляем ему, админу — bcc (партнёр
    # не видит, что копия ушла оператору). Если email партнёра нет —
    # отправляем только админу как архив.
    to_addresses = [recipient] if recipient else [admin_email]
    bcc_addresses = [admin_email] if recipient and admin_email else []

    email = EmailMessage(
        subject=rendered["subject"],
        body=rendered["body"],
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@expera.ge"),
        to=to_addresses,
        bcc=bcc_addresses,
    )
    email.attach(
        filename=pretty_pdf_filename(agreement),
        content=pdf_bytes,
        mimetype="application/pdf",
    )
    email.send(fail_silently=False)

    AgreementEventLog.objects.create(
        agreement=agreement,
        action="email_sent",
        result="success",
        details={
            "to": _redact_email(to_addresses[0]),
            "bcc": _redact_email(bcc_addresses[0]) if bcc_addresses else "",
            "locale": locale,
        },
    )

    logger.info(
        "send_signed_agreement_email: sent id=%s to=%s bcc=%s",
        agreement_id, _redact_email(to_addresses[0]),
        _redact_email(bcc_addresses[0]) if bcc_addresses else "—",
    )

from __future__ import annotations
import base64
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
import hashlib
import json
from typing import Any

from catalog.constants import IMAGE_POSITION_Y_CENTER

from django.conf import settings
from django.core.cache import cache
from django.template.loader import render_to_string
from django.utils import timezone

from certificates.models import Certificate
from certificates.variant_summary import (
    duration_label as variant_duration_label,
    format_duration as format_variant_duration,
    group_label,
    group_value_title,
    variant_snapshot,
)


PDF_LOCALES = {"ru", "en", "ka"}
PDF_UI_CACHE_TTL_SECONDS = int(getattr(settings, "CERTIFICATE_PDF_UI_CACHE_TTL_SECONDS", 15 * 60))


def get_certificate_layout_density(sender_message: str) -> int:
    """Возвращает "плотность" печатного шаблона (0..2) по длине поздравления.

    0 — стандартная типографика.
    1 — компактнее для длинного текста.
    2 — максимально компактно (в рамках читаемости), чтобы укладываться в 1 страницу.
    """

    normalized = (sender_message or "").strip()
    length = len(normalized)
    if length >= 221:
        return 2
    if length >= 141:
        return 1
    return 0


# 20x20 PNG (обрезан прозрачный padding) из web-ассета `/icon.png`.
# Вшиваем как base64, чтобы PDF был самодостаточным и не зависел от доступа API к web-домену.
_BRAND_LOGO_PNG_BASE64 = (
    """
    iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAAEh0lEQVR42n2UW2xUVRSG/7XPOZ3pTGd6
    m2GgVKC0abVGCGK8hEsVQ6kx8FAy1QRigiFFHxTCg1FJnE4MMT5ohAe8RgghSKbhQRSBIIyNbQmhBNNw7VRoirTFdtrOTOd2ztl7+dBWgSDraSf/yr+T9ef/gAeGQxAAkP2hbtHE/oUlAMAMmhEFOKqDozqiUR3MOpgJDxsGiEMQzBB83j9XdlX9Jjvq9nFnnefrnlYjyBFtdvfhDvdoDBABDAAcgZaf66s23MYxWM4bg1nftuqXLowwAO/I54sTomQNRMkyTQTKi9g/loiXfYhaXxLMBCIGz5qufz1gbty4avaniVMLqv48XVoMAN7eT5/RBz47goG9aSN1nOfafbzQvss+ZsbNfBAAEI3qAEAcCgn0ny8Cyg9C01bBTK9Gs7hOLe0SBASOHto9XjH5nuVhvdpVhSrfEmtMFmLclvYdBAyZMnejytEGZh1Etg4AMD05FKifFZAUUgy3twfR9MtKx83eushwPr/BupxQG5YutZfULtGiKUtPKcbEGEPqSoc943FlOsz7g2lo0GffK97q/r42fJGx60Cu/puz6ifLUpvGp1Td3YTy948rOjFo4jozLqVb701anz1mKMSCAMUdRJvXXVw/lSrbcs2OmciVFjz/Si39rhOuWToSccnxP5JgTdMwmmHkzAsgN+NcciVOerp1EHFNU58jHKZ8MBjRAPC8KdeuQQInDSGQX4RznYQKdwa3B/Icj01BKVao8gkM56+h/ddeXDCfRTmdQHNuJ+Fsejk8RptnQu1MNTpjB56IPZkyjN7OwjRFKAPNqIBdJAnFiuEC4CSg3GnjsTkGMvE3scO3H6fYDb+1FZpxVAe0SkDUq5xcACDmz2dXzZMl4oppWoJKdK3AAKBBMYMzAFwkdfccA1cmu6yh8oMIsoZ1lAawZ/qGa5w/Fu1Jdme3e0cBoFqO1xvsQqXJKIATupNhS8FWSoKKSHqNUt11Iz9OaXpj8AxJhHg6XWYBgAVCLKa2e0f3tfYYAOB3DCyq1AbhM1PkTBGMhIQaleTKsnycSvX625Sr7ss0D54puVnT1OdAmNR050iBiHWESSEUEq3h5fY2AG5v//wCM4XMWB35p8pR6mTMcTutGi4z9L+sZD4/1bx3yN9RGeHC/ho7jE/sq5jUDuFFKBCp+7rMTU1eaRf3a2m///LQCnU3WwVQsfRoZcaQnY/FVe61rfHaSw2ro3rHRy80IuA4DilHMJl7Favdl9AGollkURgqv2n50wXS0aPGAiwmn5JmOmCoXADDWWd7YmS0dRm2TAIEsBIgUjhtvg2mO2g0jiES0dDSImea0SCYOxjvpp6DkWG4cxY8lkP7uyyOybL3F9/64jt+p8ZhjW0+TGx3aW30JUIhQWsLvsIMpdDSIqdTBoCrHUwElh9nXhaLDSFumw7EzCOain2gd90Y4IaQjlsXNVFsjbJUWSB0D0b/h9Dpw4UV8qQvJ0/N7+Zv5639Vw9GNH40Ux8wjEADAKvTs8HuKd7xn1FQY9xPEGaext0j5h9UdDBcwrZz1AAAAABJRU5ErkJggg==
    """
    .strip()
    .replace("\n", "")
    .replace(" ", "")
)


def format_gel_amount(value: str, locale: str) -> str:
    """Формат как на клиенте: до 2 знаков, без хвоста .00."""
    from decimal import Decimal, InvalidOperation

    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return str(value)

    quantized = parsed.quantize(Decimal("0.01"))
    text = f"{quantized:f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")

    # Лёгкое приближение к Intl: в ru/ka используем пробелы как разделители тысяч.
    if locale in {"ru", "ka"}:
        if "." in text:
            int_part, frac = text.split(".", 1)
            int_part = f"{int(int_part):,}".replace(",", " ")
            return f"{int_part}.{frac}"
        return f"{int(text):,}".replace(",", " ")

    # en
    if "." in text:
        int_part, frac = text.split(".", 1)
        return f"{int(int_part):,}.{frac}"
    return f"{int(text):,}"


def build_brand_logo_png_data_url() -> str:
    return f"data:image/png;base64,{_BRAND_LOGO_PNG_BASE64}"


def _safe_locale(value: str | None, *, fallback: str = "ru") -> str:
    if value in PDF_LOCALES:
        return value
    return fallback


def _pick_i18n(i18n: dict[str, Any] | None, locale: str) -> str:
    if not isinstance(i18n, dict):
        return ""
    return str(i18n.get(locale) or i18n.get("ru") or i18n.get("en") or "")


_MONTH_NAMES: dict[str, list[str]] = {
    "ru": [
        "января", "февраля", "марта", "апреля", "мая", "июня",
        "июля", "августа", "сентября", "октября", "ноября", "декабря",
    ],
    "en": [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ],
    "ka": [
        "იანვარი", "თებერვალი", "მარტი", "აპრილი", "მაისი", "ივნისი",
        "ივლისი", "აგვისტო", "სექტემბერი", "ოქტომბერი", "ნოემბერი", "დეკემბერი",
    ],
}


def _format_date_locale(dt, locale: str) -> str:
    """Форматирует datetime как '22 февраля 2026'."""
    month = _MONTH_NAMES.get(locale, _MONTH_NAMES["ru"])[dt.month - 1]
    return f"{dt.day} {month} {dt.year}"


def build_certificate_public_url(public_id: str, locale: str) -> str:
    safe_locale = _safe_locale(locale)
    base = getattr(settings, "PUBLIC_WEB_BASE_URL", "http://localhost:3000").rstrip("/")
    return f"{base}/{safe_locale}/certificates/{public_id}"


def get_certificate_pdf_texts(locale: str) -> dict[str, str]:
    safe_locale = _safe_locale(locale)

    # ВНИМАНИЕ: эти клиентские строки ДУБЛИРУЮТ карточку (apps/web/messages/*.json,
    # namespace `certificate` / `certificate.print`). Два рендера сертификата
    # (React-карточка ↔ этот PDF) намеренно раздельны, но контент обязан совпадать:
    # меняешь подпись/шаг/сноску здесь — меняй и в messages (и наоборот). См. TECHDEBT T6.
    texts: dict[str, dict[str, str]] = {
        "ru": {
            "title": "Подарочный сертификат",
            "short_code": "Номер сертификата",
            "amount": "Стоимость услуги",
            "people_count": "Количество человек",
            "balance": "Остаток",
            "valid_from": "Действителен с",
            "expires_at": "Действителен до",
            "validity": "Срок действия",
            "validity_value": "12 месяцев",
            "service": "Услуга",
            "message": "Поздравительный текст",
            "recipient": "Получатель",
            "link": "Ссылка на сертификат",
            "brand": "Expera",
            "qr_hint": "Сканируйте QR, чтобы открыть страницу сертификата",
            "footnote": "* Активация и информация о сертификате доступны на странице сертификата по QR-коду.",
            "step1": "Откройте страницу сертификата по QR-коду.",
            "step2": "Активируйте выбранную услугу.",
            "step3": "После активации следуйте шагам бронирования на странице сертификата.",
        },
        "en": {
            "title": "Gift certificate",
            "short_code": "Certificate number",
            "amount": "Service price",
            "people_count": "People count",
            "balance": "Remaining balance",
            "valid_from": "Valid from",
            "expires_at": "Valid until",
            "validity": "Validity period",
            "validity_value": "12 months",
            "service": "Experience",
            "message": "Greeting text",
            "recipient": "Recipient",
            "link": "Certificate link",
            "brand": "Expera",
            "qr_hint": "Scan the QR code to open the certificate page",
            "footnote": "* Activation and certificate details are available on the certificate page via QR code.",
            "step1": "Open the certificate page via the QR code.",
            "step2": "Activate your selected service.",
            "step3": "After activation, follow the booking steps on the certificate page.",
        },
        "ka": {
            "title": "სასაჩუქრე სერტიფიკატი",
            "short_code": "სერტიფიკატის ნომერი",
            "amount": "სერვისის ღირებულება",
            "people_count": "ადამიანების რაოდენობა",
            "balance": "ნაშთი",
            "valid_from": "მოქმედია",
            "expires_at": "მოქმედების ვადა",
            "validity": "მოქმედების ვადა",
            "validity_value": "12 თვე",
            "service": "სერვისი",
            "message": "მისალოცი ტექსტი",
            "recipient": "მიმღები",
            "link": "სერტიფიკატის ბმული",
            "brand": "Expera",
            "qr_hint": "დაასკანერეთ QR, რომ გახსნათ სერტიფიკატის გვერდი",
            "footnote": "* აქტივაცია და სერტიფიკატის ინფორმაცია ხელმისაწვდომია სერტიფიკატის გვერდზე QR კოდის საშუალებით.",
            "step1": "გახსენით სერტიფიკატის გვერდი QR კოდით.",
            "step2": "გააქტიურეთ არჩეული სერვისი.",
            "step3": "აქტივაციის შემდეგ მიჰყევით დაჯავშნის ნაბიჯებს სერტიფიკატის გვერდზე.",
        },
    }

    return texts[safe_locale]


def build_qr_png_data_url(value: str) -> str:
    # QR в PNG, чтобы WeasyPrint стабильно рендерил.
    import qrcode

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=1,
    )
    qr.add_data(value)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


@dataclass(frozen=True)
class CertificatePdfContext:
    locale: str
    layout_density: int
    certificate_public_id: str
    certificate_short_code: str
    certificate_url: str
    qr_data_url: str

    brand_logo_data_url: str

    recipient_name: str
    sender_message: str

    experience_title: str
    experience_description: str
    cover_image_url: str
    cover_image_position_y: int

    initial_amount_gel: str
    person_count: int
    show_person_count: bool
    duration_label: str
    duration_value: str
    show_duration: bool
    variant_group_label: str
    variant_group_value: str
    show_variant_group: bool
    balance_gel: str
    show_balance: bool
    valid_from: str
    expires_at: str

    texts: dict[str, str]


def build_certificate_pdf_context(certificate: Certificate, locale: str) -> CertificatePdfContext:
    safe_locale = _safe_locale(locale, fallback=_safe_locale(certificate.locale))

    certificate_url = build_certificate_public_url(str(certificate.public_id), safe_locale)

    # Данные услуги берём из snapshot, чтобы PDF не менялся из-за live-правок.
    # Если пользователь выбрал другую услугу (до активации) — используем snapshot выбранной.
    use_selected_snapshot = bool(getattr(certificate, "selected_experience_id", None))

    selected_title_i18n = getattr(certificate, "selected_experience_title_i18n", None)
    selected_desc_i18n = getattr(certificate, "selected_experience_short_description_i18n", None)
    selected_cover = (getattr(certificate, "selected_experience_cover_image_url", "") or "").strip()

    gifted_title_i18n = getattr(certificate, "gifted_experience_title_i18n", None)
    gifted_desc_i18n = getattr(certificate, "gifted_experience_short_description_i18n", None)
    gifted_cover = (getattr(certificate, "gifted_experience_cover_image_url", "") or "").strip()

    if use_selected_snapshot:
        experience_title = _pick_i18n(selected_title_i18n, safe_locale) or _pick_i18n(gifted_title_i18n, safe_locale)
        experience_description = _pick_i18n(selected_desc_i18n, safe_locale) or _pick_i18n(gifted_desc_i18n, safe_locale)
        cover_image_url = selected_cover or gifted_cover
        # Выравнивание живое (снапшот-полей под него нет — см. TECHDEBT), но брать
        # его надо у той услуги, чей URL победил в цепочке выше: иначе кадрирование
        # разъедется с картинкой, когда снапшот выбранной услуги пуст.
        position_source = (
            certificate.selected_experience if selected_cover else certificate.gifted_experience
        )
    else:
        experience_title = _pick_i18n(gifted_title_i18n, safe_locale)
        experience_description = _pick_i18n(gifted_desc_i18n, safe_locale)
        cover_image_url = gifted_cover
        position_source = certificate.gifted_experience

    # Fallback для старых сертификатов без snapshot (самый последний).
    if not experience_title and certificate.gifted_experience:
        experience_title = (
            getattr(certificate.gifted_experience, f"title_{safe_locale}", "")
            or certificate.gifted_experience.title
        )

    if not experience_description and certificate.gifted_experience:
        experience_description = (
            getattr(certificate.gifted_experience, f"short_description_{safe_locale}", "")
            or certificate.gifted_experience.short_description
            or ""
        )

    if not cover_image_url and certificate.gifted_experience:
        from catalog.utils import get_experience_cover

        fallback_cover = get_experience_cover(certificate.gifted_experience)
        cover_image_url = fallback_cover.url.strip()
        position_source = certificate.gifted_experience

    cover_image_position_y = IMAGE_POSITION_Y_CENTER
    if position_source is not None:
        from catalog.utils import get_experience_cover

        cover_image_position_y = get_experience_cover(position_source).position_y

    valid_from = _format_date_locale(timezone.localtime(certificate.valid_from), safe_locale)
    expires_at = _format_date_locale(timezone.localtime(certificate.expires_at), safe_locale)

    texts = get_certificate_pdf_texts(safe_locale)

    person_count = None
    if use_selected_snapshot:
        person_count = getattr(certificate, "selected_experience_person_count", None)

    if not person_count:
        person_count = getattr(certificate, "gifted_experience_person_count", None)

    if not person_count:
        person_count = 1

    # Оси после количества человек берём из снапшота: правка формата в админке
    # не должна менять уже выпущенный сертификат.
    snapshot = variant_snapshot(certificate, use_selected=use_selected_snapshot)
    duration_value = format_variant_duration(snapshot.get("duration_minutes"), safe_locale)
    variant_group_value = group_value_title(snapshot, safe_locale)

    return CertificatePdfContext(
        locale=safe_locale,
        layout_density=get_certificate_layout_density((certificate.sender_message or "").strip()),
        certificate_public_id=str(certificate.public_id),
        certificate_short_code=certificate.short_code,
        certificate_url=certificate_url,
        qr_data_url=build_qr_png_data_url(certificate_url),
        brand_logo_data_url=build_brand_logo_png_data_url(),
        recipient_name=(certificate.recipient_name or "").strip(),
        sender_message=(certificate.sender_message or "").strip(),
        experience_title=experience_title,
        experience_description=experience_description,
        cover_image_url=cover_image_url,
        cover_image_position_y=cover_image_position_y,
        initial_amount_gel=format_gel_amount(str(certificate.initial_amount_gel), safe_locale),
        person_count=int(person_count),
        show_person_count=int(person_count) > 1,
        duration_label=variant_duration_label(safe_locale),
        duration_value=duration_value,
        show_duration=bool(duration_value),
        variant_group_label=group_label(snapshot, safe_locale),
        variant_group_value=variant_group_value,
        show_variant_group=bool(variant_group_value),
        balance_gel=format_gel_amount(str(certificate.balance_gel), safe_locale),
        show_balance=certificate.balance_gel != certificate.initial_amount_gel,
        valid_from=valid_from,
        expires_at=expires_at,
        texts=texts,
    )


def render_certificate_pdf(*, certificate: Certificate, locale: str, base_url: str | None = None) -> bytes:
    """Рендерит PDF сертификата из backend-шаблона.

    `base_url` нужен WeasyPrint для относительных путей (если появятся).
    """

    context = build_certificate_pdf_context(certificate, locale)

    html = render_to_string(
        "certificates/pdf/certificate.html",
        {
            "ctx": context,
        },
    )

    try:
        from weasyprint import HTML
        from weasyprint.urls import default_url_fetcher
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(
            "WeasyPrint is not available. Ensure system deps are installed and weasyprint is in requirements."
        ) from exc

    resolved_base_url = base_url or getattr(settings, "PUBLIC_WEB_BASE_URL", "http://localhost:3000")

    def safe_url_fetcher(url: str):
        try:
            return default_url_fetcher(url)
        except Exception:
            return {
                "string": _transparent_png_bytes(),
                "mime_type": "image/png",
            }

    return HTML(string=html, base_url=resolved_base_url, url_fetcher=safe_url_fetcher).write_pdf()


def _build_ui_pdf_cache_key(certificate: Certificate, locale: str) -> str:
    safe_locale = _safe_locale(locale, fallback=_safe_locale(getattr(certificate, "locale", None)))
    cache_payload = {
        "public_id": str(certificate.public_id),
        "locale": safe_locale,
        "updated_at": (certificate.updated_at.isoformat() if getattr(certificate, "updated_at", None) else ""),
        "balance_gel": str(certificate.balance_gel),
        "selected_experience_id": str(getattr(certificate, "selected_experience_id", "") or ""),
        "gifted_experience_title_i18n": getattr(certificate, "gifted_experience_title_i18n", {}) or {},
        "gifted_experience_short_description_i18n": getattr(certificate, "gifted_experience_short_description_i18n", {}) or {},
        "gifted_experience_cover_image_url": getattr(certificate, "gifted_experience_cover_image_url", "") or "",
        "gifted_experience_person_count": int(getattr(certificate, "gifted_experience_person_count", 1) or 1),
        "selected_experience_title_i18n": getattr(certificate, "selected_experience_title_i18n", {}) or {},
        "selected_experience_short_description_i18n": getattr(certificate, "selected_experience_short_description_i18n", {}) or {},
        "selected_experience_cover_image_url": getattr(certificate, "selected_experience_cover_image_url", "") or "",
        "selected_experience_person_count": int(getattr(certificate, "selected_experience_person_count", 1) or 1),
        "recipient_name": (getattr(certificate, "recipient_name", "") or "").strip(),
        "sender_message": (getattr(certificate, "sender_message", "") or "").strip(),
    }
    raw = json.dumps(cache_payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"certificates:pdf:ui:v1:{digest}"


def render_certificate_pdf_for_ui(*, certificate: Certificate, locale: str, base_url: str | None = None) -> bytes:
    """Рендерит PDF для ручного скачивания с коротким server-side TTL-кэшем."""

    if PDF_UI_CACHE_TTL_SECONDS <= 0:
        return render_certificate_pdf(certificate=certificate, locale=locale, base_url=base_url)

    cache_key = _build_ui_pdf_cache_key(certificate, locale)
    cached_pdf = cache.get(cache_key)
    if isinstance(cached_pdf, bytes) and cached_pdf:
        return cached_pdf

    pdf_bytes = render_certificate_pdf(certificate=certificate, locale=locale, base_url=base_url)
    cache.set(cache_key, pdf_bytes, timeout=PDF_UI_CACHE_TTL_SECONDS)
    return pdf_bytes


@lru_cache(maxsize=1)
def _transparent_png_bytes() -> bytes:
    # Прозрачный PNG 1x1 (base64)
    return base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO2x9m8AAAAASUVORK5CYII="
    )

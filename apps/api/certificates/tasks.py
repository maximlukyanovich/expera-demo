from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from celery.utils.log import get_task_logger
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.mail import EmailMessage, send_mail
from django.db import transaction
from django.utils import timezone

from certificates.models import Certificate


logger = get_task_logger(__name__)


EMAIL_LOCALES = {"ru", "en", "ka"}
EMAIL_PDF_ARTIFACT_TTL_DAYS = int(getattr(settings, "CERTIFICATE_PDF_EMAIL_ARTIFACT_TTL_DAYS", 30))


def redact_email(value: str) -> str:
    """Маскирует email для логов (не пишем PII)."""

    safe = (value or "").strip()
    if not safe or "@" not in safe:
        return ""
    _, domain = safe.split("@", 1)
    return f"***@{domain.strip().lower()}"


def format_valid_from(dt) -> str:
    return timezone.localtime(dt).strftime("%Y-%m-%d %H:%M")


# Дефолтные email-шаблоны: одно целое письмо (subject + body) на пару
# (kind, locale). Используются, если в админке нет переопределения в
# модели `EmailTemplate` (см. certificates/models.py).
_EMAIL_DEFAULTS: dict[str, dict[str, dict[str, str]]] = {
    "recipient_certificate": {
        "ru": {
            "subject": "Expera — ваш подарочный сертификат",
            "body": (
                "{greeting}"
                "Ваш подарочный сертификат Expera готов.\n"
                "\n"
                "{experience_line}"
                "Номер сертификата: {short_code}\n"
                "Стоимость услуги: {amount} ₾\n"
                "Действует с: {valid_from}\n"
                "Действителен до: {expires_at}\n"
                "Ссылка на сертификат: {url}\n"
                "{sender_message_block}"
                "{privacy_notice_block}"
            ),
        },
        "en": {
            "subject": "Expera — your gift certificate",
            "body": (
                "{greeting}"
                "Your Expera gift certificate is ready.\n"
                "\n"
                "{experience_line}"
                "Certificate number: {short_code}\n"
                "Service price: {amount} ₾\n"
                "Valid from: {valid_from}\n"
                "Valid until: {expires_at}\n"
                "Certificate link: {url}\n"
                "{sender_message_block}"
                "{privacy_notice_block}"
            ),
        },
        "ka": {
            "subject": "Expera — თქვენი სასაჩუქრე სერტიფიკატი",
            "body": (
                "{greeting}"
                "თქვენი Expera-ს სასაჩუქრე სერტიფიკატი მზად არის.\n"
                "\n"
                "{experience_line}"
                "სერტიფიკატის ნომერი: {short_code}\n"
                "სერვისის ღირებულება: {amount} ₾\n"
                "მოქმედებს: {valid_from}\n"
                "მოქმედების ვადა: {expires_at}\n"
                "სერტიფიკატის ბმული: {url}\n"
                "{sender_message_block}"
                "{privacy_notice_block}"
            ),
        },
    },
    "buyer_certificate": {
        "ru": {
            "subject": "Expera — покупка сертификата подтверждена",
            "body": (
                "Покупка подарочного сертификата Expera подтверждена.\n"
                "\n"
                "Номер сертификата: {short_code}\n"
                "Получателю письмо будет отправлено: {valid_from}\n"
                "Ссылка на сертификат (будет доступна с начала действия): {url}\n"
                "\n"
                "{offer_terms_line}"
                "Право отказа: до активации сертификата — в течение всего срока его "
                "действия и 30 дней после истечения; после активации, но до оказания "
                "услуги — в течение 14 календарных дней с даты покупки. "
                "Запросить возврат: {refund_request_url}\n"
                "{early_performance_line}"
                "\n"
                "В приложении: PDF-инвойс об оплате и копия сертификата.\n"
            ),
        },
        "en": {
            "subject": "Expera — certificate purchase confirmed",
            "body": (
                "Your Expera gift certificate purchase is confirmed.\n"
                "\n"
                "Certificate number: {short_code}\n"
                "The recipient email will be sent on: {valid_from}\n"
                "Certificate link (available from the start time): {url}\n"
                "\n"
                "{offer_terms_line}"
                "Right of withdrawal: before the certificate is activated — during its "
                "entire validity period and for 30 days after expiry; after activation "
                "but before the service is provided — within 14 calendar days from the "
                "purchase date. To request a refund: {refund_request_url}\n"
                "{early_performance_line}"
                "\n"
                "Attached: payment invoice PDF and a copy of the certificate.\n"
            ),
        },
        "ka": {
            "subject": "Expera — სერტიფიკატის შეძენა დადასტურდა",
            "body": (
                "Expera-ს სასაჩუქრე სერტიფიკატის შეძენა დადასტურდა.\n"
                "\n"
                "სერტიფიკატის ნომერი: {short_code}\n"
                "მიმღებს წერილი გაეგზავნება: {valid_from}\n"
                "სერტიფიკატის ბმული (ხელმისაწვდომი იქნება მოქმედების დაწყებიდან): {url}\n"
                "\n"
                "{offer_terms_line}"
                "უარის თქმის უფლება: სერტიფიკატის აქტივაციამდე — მოქმედების მთელი ვადის "
                "განმავლობაში და ვადის გასვლიდან 30 დღის განმავლობაში; აქტივაციის შემდეგ, "
                "მაგრამ მომსახურების გაწევამდე — შეძენიდან 14 კალენდარული დღის "
                "განმავლობაში. თანხის დაბრუნების მოთხოვნა: {refund_request_url}\n"
                "{early_performance_line}"
                "\n"
                "დანართში: გადახდის PDF-ინვოისი და სერტიფიკატის ასლი.\n"
            ),
        },
    },
    "pre_expiry_certificate": {
        "ru": {
            "subject": "Ваш сертификат Expera скоро истекает",
            "body": (
                "{greeting}"
                "Напоминаем, что срок действия вашего сертификата Expera скоро истекает.\n"
                "\n"
                "Сертификат: {short_code}\n"
                "Услуга: {experience_title}\n"
                "Партнёр: {partner_name}\n"
                "Действителен до: {expires_at}\n"
                "\n"
                "Чтобы воспользоваться сертификатом, откройте его страницу и активируйте "
                "до окончания срока действия:\n"
                "\n"
                "{url}\n"
                "\n"
                "После активации вы получите контакты партнёра и сможете согласовать "
                "удобную дату оказания услуги.\n"
                "\n"
                "Актуальная информация о сертификате, сроке действия и правилах использования "
                "доступна на странице сертификата.\n"
                "\n"
                "Если у вас возникли вопросы, напишите нам: {support_email}\n"
                "\n"
                "Expera\n"
            ),
        },
        "en": {
            "subject": "Your Expera voucher expires soon",
            "body": (
                "{greeting}"
                "This is a reminder that your Expera voucher will expire soon.\n"
                "\n"
                "Voucher: {short_code}\n"
                "Experience: {experience_title}\n"
                "Partner: {partner_name}\n"
                "Valid until: {expires_at}\n"
                "\n"
                "To use your voucher, please open the voucher page and activate it before "
                "the expiry date:\n"
                "\n"
                "{url}\n"
                "\n"
                "After activation, you will receive the partner's contact details and will be "
                "able to arrange a convenient date for the service.\n"
                "\n"
                "The current voucher details, validity period and usage rules are available "
                "on the voucher page.\n"
                "\n"
                "If you have any questions, contact us at: {support_email}\n"
                "\n"
                "Expera\n"
            ),
        },
        "ka": {
            "subject": "თქვენი Expera-ს ვაუჩერის ვადა მალე იწურება",
            "body": (
                "{greeting}"
                "შეგახსენებთ, რომ თქვენი Expera-ს ვაუჩერის მოქმედების ვადა მალე იწურება.\n"
                "\n"
                "ვაუჩერი: {short_code}\n"
                "სერვისი: {experience_title}\n"
                "პარტნიორი: {partner_name}\n"
                "მოქმედებს: {expires_at}-მდე\n"
                "\n"
                "ვაუჩერით სარგებლობისთვის გახსენით მისი გვერდი და გააქტიურეთ "
                "ვადის ამოწურვამდე:\n"
                "\n"
                "{url}\n"
                "\n"
                "აქტივაციის შემდეგ მიიღებთ პარტნიორის საკონტაქტო მონაცემებს და შეძლებთ "
                "მოსახერხებელი თარიღის შეთანხმებას.\n"
                "\n"
                "სერტიფიკატის მიმდინარე დეტალები, მოქმედების ვადა და გამოყენების წესები "
                "ხელმისაწვდომია სერტიფიკატის გვერდზე.\n"
                "\n"
                "კითხვების შემთხვევაში მოგვწერეთ: {support_email}\n"
                "\n"
                "Expera\n"
            ),
        },
    },
}


class _SafeFormatDict(dict):
    """dict-подобный контейнер: отсутствующий ключ → пустая строка.

    Используется с `str.format_map`, чтобы опечатка в админском шаблоне
    не роняла отправку письма.
    """

    def __missing__(self, key: str) -> str:
        return ""


# Локализованные метки для блока «Поздравительный текст», которые
# подставляются в шаблон. Вынесены отдельно, чтобы не ломать админ-шаблон,
# когда у сертификата нет sender_message — блок схлопывается в пусто.
_SENDER_MESSAGE_LABELS: dict[str, str] = {
    "ru": "Поздравительный текст:",
    "en": "Greeting text:",
    "ka": "მისალოცი ტექსტი:",
}

_RECIPIENT_GREETING_TEMPLATES: dict[str, str] = {
    "ru": "Здравствуйте, {name}!\n\n",
    "en": "Hello, {name}!\n\n",
    "ka": "გამარჯობა, {name}!\n\n",
}

_RECIPIENT_EXPERIENCE_LINE_TEMPLATES: dict[str, str] = {
    "ru": "Услуга: {title}\n",
    "en": "Experience: {title}\n",
    "ka": "სერვისი: {title}\n",
}

# Уведомление Получателю об источнике его данных (закон «О защите персональных
# данных», ст. 25: данные получены не от субъекта). Дарителя называем только
# ролью — имени Покупателя в данных и нет. Два варианта на локаль, потому что
# имя Получателя необязательно и «имя и/или email» в письме читается плохо.
_PRIVACY_NOTICE_TEMPLATES: dict[str, dict[str, str]] = {
    "ru": {
        "with_name": (
            "\nВаши имя и email нам передал Покупатель, оформивший этот подарочный "
            "сертификат; мы используем их для доставки и обслуживания сертификата. "
            "Ответственный за обработку: {operator_name}, {operator_email}. "
            "Подробнее о целях, основаниях и ваших правах — в Политике "
            "конфиденциальности: {privacy_url}\n"
        ),
        "email_only": (
            "\nВаш email нам передал Покупатель, оформивший этот подарочный "
            "сертификат; мы используем его для доставки и обслуживания сертификата. "
            "Ответственный за обработку: {operator_name}, {operator_email}. "
            "Подробнее о целях, основаниях и ваших правах — в Политике "
            "конфиденциальности: {privacy_url}\n"
        ),
    },
    "en": {
        "with_name": (
            "\nYour name and email address were provided to us by the Buyer who "
            "arranged this gift certificate; we use them to deliver and administer "
            "the certificate. Data controller: {operator_name}, {operator_email}. "
            "For the purposes, legal bases and your rights, see the Expera Privacy "
            "Policy: {privacy_url}\n"
        ),
        "email_only": (
            "\nYour email address was provided to us by the Buyer who arranged this "
            "gift certificate; we use it to deliver and administer the certificate. "
            "Data controller: {operator_name}, {operator_email}. "
            "For the purposes, legal bases and your rights, see the Expera Privacy "
            "Policy: {privacy_url}\n"
        ),
    },
    "ka": {
        "with_name": (
            "\nთქვენი სახელი და email მოგვაწოდა მყიდველმა, რომელმაც ეს სასაჩუქრე "
            "სერტიფიკატი გააფორმა; მათ ვიყენებთ სერტიფიკატის მიწოდებისა და "
            "მომსახურებისთვის. დამუშავებაზე პასუხისმგებელი პირი: {operator_name}, "
            "{operator_email}. ვრცლად მიზნების, საფუძვლებისა და თქვენი უფლებების "
            "შესახებ — კონფიდენციალურობის პოლიტიკაში: {privacy_url}\n"
        ),
        "email_only": (
            "\nთქვენი email მოგვაწოდა მყიდველმა, რომელმაც ეს სასაჩუქრე სერტიფიკატი "
            "გააფორმა; მას ვიყენებთ სერტიფიკატის მიწოდებისა და მომსახურებისთვის. "
            "დამუშავებაზე პასუხისმგებელი პირი: {operator_name}, {operator_email}. "
            "ვრცლად მიზნების, საფუძვლებისა და თქვენი უფლებების შესახებ — "
            "კონფიდენციალურობის პოლიტიკაში: {privacy_url}\n"
        ),
    },
}

# Строка «Условия покупки» письма Покупателю: с редакцией оферты, если сервер
# её знает (env LEGAL_OFFER_VERSION зафиксирован на заказе), иначе без неё.
# Подтверждение согласия на раннее оказание (если Покупатель дал его на
# чекауте): фиксация на «долговечном носителе», что право отказа утрачивается
# после полного оказания услуги. Без согласия строка схлопывается.
_BUYER_EARLY_PERFORMANCE_TEMPLATES: dict[str, str] = {
    "ru": (
        "Вы согласились, что услуга может быть оказана до истечения 14-дневного "
        "срока отказа; после полного оказания услуги право отказа утрачивается.\n"
    ),
    "en": (
        "You agreed that the service may be provided before the 14-day withdrawal "
        "period expires; once the service has been fully provided, the right of "
        "withdrawal is lost.\n"
    ),
    "ka": (
        "თქვენ დაეთანხმეთ, რომ მომსახურება შეიძლება გაწეულ იქნეს უარის თქმის "
        "14-დღიანი ვადის გასვლამდე; მომსახურების სრულად გაწევის შემდეგ უარის "
        "თქმის უფლება იკარგება.\n"
    ),
}

_BUYER_OFFER_TERMS_TEMPLATES: dict[str, dict[str, str]] = {
    "ru": {
        "with_version": "Условия покупки — Публичная оферта (редакция от {version}): {offer_url}\n",
        "plain": "Условия покупки — Публичная оферта: {offer_url}\n",
    },
    "en": {
        "with_version": "Purchase terms — Public Offer (version dated {version}): {offer_url}\n",
        "plain": "Purchase terms — Public Offer: {offer_url}\n",
    },
    "ka": {
        "with_version": "შეძენის პირობები — საჯარო ოფერტი ({version} რედაქცია): {offer_url}\n",
        "plain": "შეძენის პირობები — საჯარო ოფერტი: {offer_url}\n",
    },
}


def _operator_contact(locale: str) -> tuple[str, str]:
    """Имя оператора (с организационно-правовой формой) и публичный email.

    Тот же источник, что у инвойса, — чтобы ответственный за обработку в письме
    назывался так же, как продавец-агент в приложенных документах.
    """

    from certificates.invoice import _operator_info

    info = _operator_info(locale)
    return info["name"], info["email"]


def build_recipient_email_context(
    *,
    certificate: Certificate,
    locale: str,
    url: str,
    experience_title: str,
) -> dict[str, str]:
    """Контекст плейсхолдеров для шаблона письма получателю.

    Плейсхолдеры `{greeting}`, `{experience_line}`, `{sender_message_block}`
    приходят уже готовыми подстроками — это позволяет шаблону оставаться
    линейным (без условной логики) и всё равно корректно схлопывать блоки,
    когда поле у сертификата пусто.
    """

    safe_locale = locale if locale in EMAIL_LOCALES else "ru"

    greeting = ""
    if certificate.recipient_name:
        greeting = _RECIPIENT_GREETING_TEMPLATES[safe_locale].format(
            name=certificate.recipient_name,
        )

    experience_line = ""
    if experience_title:
        experience_line = _RECIPIENT_EXPERIENCE_LINE_TEMPLATES[safe_locale].format(
            title=experience_title,
        )

    sender_message_block = ""
    if certificate.sender_message:
        label = _SENDER_MESSAGE_LABELS[safe_locale]
        sender_message_block = f"\n{label}\n{certificate.sender_message}\n"

    operator_name, operator_email = _operator_contact(safe_locale)
    notice_variant = "with_name" if certificate.recipient_name else "email_only"
    privacy_notice_block = _PRIVACY_NOTICE_TEMPLATES[safe_locale][notice_variant].format(
        operator_name=operator_name,
        operator_email=operator_email,
        privacy_url=f"{settings.PUBLIC_WEB_BASE_URL}/{safe_locale}/privacy",
    )

    return {
        "greeting": greeting,
        "experience_line": experience_line,
        "experience_title": experience_title or "",
        "amount": str(certificate.initial_amount_gel),
        "valid_from": format_valid_from(certificate.valid_from),
        "expires_at": format_valid_from(certificate.expires_at),
        "url": url,
        "short_code": certificate.short_code or "",
        "sender_message_block": sender_message_block,
        "privacy_notice_block": privacy_notice_block,
    }


def build_buyer_email_context(*, certificate: Certificate, locale: str, url: str) -> dict[str, str]:
    """Контекст плейсхолдеров для письма-подтверждения Покупателю.

    Помимо данных сертификата письмо подтверждает условия на «долговечном
    носителе»: ссылку на оферту (с редакцией, зафиксированной на заказе, если
    она известна) и условия отказа; сам текст условий — в теле шаблона.
    """

    safe_locale = locale if locale in EMAIL_LOCALES else "ru"

    # Заказ хранит редакцию оферты, принятую при покупке. У старых сертификатов
    # заказа может не быть — тогда строка редакции опускается.
    from payments.models import Order

    order = (
        Order.objects.filter(certificate=certificate)
        .only("offer_version", "early_performance_consent")
        .first()
    )
    offer_version = (order.offer_version if order is not None else "").strip()

    early_performance_line = ""
    if order is not None and order.early_performance_consent:
        early_performance_line = _BUYER_EARLY_PERFORMANCE_TEMPLATES[safe_locale]

    offer_templates = _BUYER_OFFER_TERMS_TEMPLATES[safe_locale]
    offer_url = f"{settings.PUBLIC_WEB_BASE_URL}/{safe_locale}/offer"
    if offer_version:
        offer_terms_line = offer_templates["with_version"].format(
            version=offer_version,
            offer_url=offer_url,
        )
    else:
        offer_terms_line = offer_templates["plain"].format(offer_url=offer_url)

    return {
        "valid_from": format_valid_from(certificate.valid_from),
        "url": url,
        "short_code": certificate.short_code or "",
        "offer_terms_line": offer_terms_line,
        "early_performance_line": early_performance_line,
        "refund_request_url": f"{settings.PUBLIC_WEB_BASE_URL}/{safe_locale}/contacts",
    }


def build_pre_expiry_email_context(*, certificate: Certificate, locale: str) -> dict[str, str]:
    """Контекст плейсхолдеров для письма-напоминания о скором истечении.

    Партнёр берётся live из подаренной услуги (`gifted_experience.partner`) —
    снапшота партнёра на сертификате нет; `gifted_experience` — PROTECT-FK и
    переживает погашение, так что название партнёра остаётся доступным.
    """

    safe_locale = locale if locale in EMAIL_LOCALES else "ru"

    greeting = ""
    if certificate.recipient_name:
        greeting = _RECIPIENT_GREETING_TEMPLATES[safe_locale].format(
            name=certificate.recipient_name,
        )

    partner_name = ""
    gifted = certificate.gifted_experience
    if gifted is not None and getattr(gifted, "partner", None) is not None:
        partner_name = gifted.partner.name or ""

    return {
        "greeting": greeting,
        "short_code": certificate.short_code or "",
        "experience_title": pick_certificate_experience_title(certificate, safe_locale),
        "partner_name": partner_name,
        "expires_at": format_valid_from(certificate.expires_at),
        "url": build_certificate_url(str(certificate.public_id), safe_locale),
        "support_email": getattr(settings, "SUPPORT_EMAIL", "support@expera.ge"),
    }


def render_email_template(*, kind: str, locale: str, context: dict[str, str]) -> dict[str, str]:
    """Рендерит email-шаблон. Возвращает `{"subject": ..., "body": ...}`.

    Порядок: override из админки → дефолт из `_EMAIL_DEFAULTS`. Пустые поля
    в БД тоже падают на дефолт. Плейсхолдеры подставляются через `format_map`
    с silent-fallback'ом (отсутствующий ключ = пустая строка).
    """

    # Локальный импорт, чтобы модуль был подключаем в Celery-контексте
    # до полной инициализации приложения.
    from certificates.models import EmailTemplate

    safe_locale = locale if locale in EMAIL_LOCALES else "ru"
    defaults = _EMAIL_DEFAULTS[kind][safe_locale]

    subject_tpl = defaults["subject"]
    body_tpl = defaults["body"]

    try:
        row = (
            EmailTemplate.objects
            .filter(kind=kind, locale=safe_locale)
            .values_list("subject", "body")
            .first()
        )
    except Exception:
        # Любая ошибка БД — используем дефолты.
        logger.exception(
            "render_email_template: failed to read EmailTemplate, falling back "
            "to defaults (kind=%s locale=%s)",
            kind,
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


def build_certificate_url(public_id: str, locale: str) -> str:
    safe_locale = locale if locale in EMAIL_LOCALES else "ru"
    return f"{settings.PUBLIC_WEB_BASE_URL}/{safe_locale}/certificates/{public_id}"


def _build_email_pdf_storage_key(certificate: Certificate, locale: str, purpose: str) -> str:
    safe_locale = locale if locale in EMAIL_LOCALES else "ru"
    return (
        f"certificates/pdf-artifacts/{certificate.id}/"
        f"{purpose}-{safe_locale}.pdf"
    )


def get_or_create_email_pdf_artifact(*, certificate: Certificate, locale: str, purpose: str) -> bytes:
    """Возвращает детерминированный PDF-артефакт для email.

    Если артефакт уже есть и не истёк по TTL — переиспользуем его.
    Это обеспечивает идемпотентность ретраев Celery и не хранит PDF в RAM-кэше.
    """

    storage_key = _build_email_pdf_storage_key(certificate, locale, purpose)
    now = timezone.now()
    max_age_seconds = max(1, EMAIL_PDF_ARTIFACT_TTL_DAYS) * 24 * 60 * 60

    if default_storage.exists(storage_key):
        try:
            modified_at = default_storage.get_modified_time(storage_key)
        except Exception:
            modified_at = None

        if modified_at is not None:
            age_seconds = (now - modified_at).total_seconds()
            if age_seconds > max_age_seconds:
                default_storage.delete(storage_key)

    if default_storage.exists(storage_key):
        with default_storage.open(storage_key, "rb") as saved_pdf:
            return saved_pdf.read()

    from certificates.pdf import render_certificate_pdf

    pdf_bytes = render_certificate_pdf(
        certificate=certificate,
        locale=locale,
        base_url=getattr(settings, "PUBLIC_WEB_BASE_URL", "http://localhost:3000"),
    )
    default_storage.save(storage_key, ContentFile(pdf_bytes))
    return pdf_bytes


def get_or_create_buyer_invoice_pdf(*, certificate: Certificate, locale: str) -> bytes:
    """Возвращает детерминированный PDF-инвойс для письма покупателю.

    Использует общий путь хранения PDF-артефактов с тем же TTL, что и сертификатные PDF.
    """

    storage_key = _build_email_pdf_storage_key(certificate, locale, purpose="buyer_invoice")
    now = timezone.now()
    max_age_seconds = max(1, EMAIL_PDF_ARTIFACT_TTL_DAYS) * 24 * 60 * 60

    if default_storage.exists(storage_key):
        try:
            modified_at = default_storage.get_modified_time(storage_key)
        except Exception:
            modified_at = None

        if modified_at is not None:
            age_seconds = (now - modified_at).total_seconds()
            if age_seconds > max_age_seconds:
                default_storage.delete(storage_key)

    if default_storage.exists(storage_key):
        with default_storage.open(storage_key, "rb") as saved_pdf:
            return saved_pdf.read()

    from certificates.invoice import render_purchase_invoice_pdf

    pdf_bytes = render_purchase_invoice_pdf(
        certificate=certificate,
        locale=locale,
        base_url=getattr(settings, "PUBLIC_WEB_BASE_URL", "http://localhost:3000"),
    )
    default_storage.save(storage_key, ContentFile(pdf_bytes))
    return pdf_bytes


def pick_certificate_experience_title(certificate: Certificate, locale: str) -> str:
    """Берём title услуги (в нужной локали) из snapshot.

    Если пользователь выбрал другую услугу до активации, письма и PDF должны
    ссылаться на текущий выбор (selected snapshot).

    Важно: используем snapshot поля, чтобы письмо было детерминированным и
    не зависело от последующих правок услуги.
    """

    safe_locale = locale if locale in EMAIL_LOCALES else "ru"

    if getattr(certificate, "selected_experience_id", None):
        selected_snapshot = getattr(certificate, "selected_experience_title_i18n", None) or {}
        if isinstance(selected_snapshot, dict):
            value = selected_snapshot.get(safe_locale) or selected_snapshot.get("ru") or ""
            if isinstance(value, str) and value.strip():
                return value.strip()

    gifted_snapshot = getattr(certificate, "gifted_experience_title_i18n", None) or {}
    if isinstance(gifted_snapshot, dict):
        value = gifted_snapshot.get(safe_locale) or gifted_snapshot.get("ru") or ""
        if isinstance(value, str) and value.strip():
            return value.strip()

    # Fallback для старых сертификатов
    if certificate.gifted_experience:
        return getattr(certificate.gifted_experience, f"title_{safe_locale}", "") or certificate.gifted_experience.title

    return ""


@shared_task
def send_due_certificates() -> int:
    """Failsafe: sends certificates that are already due but were not emailed.

    Redis broker doesn't persist ETA/countdown tasks reliably across worker restarts.
    This periodic task makes delivery eventually consistent.
    """

    now = timezone.now()
    due_rows = list(
        Certificate.objects.filter(
            recipient_email_sent_at__isnull=True,
            valid_from__lte=now,
        )
        .order_by("valid_from")
        .values_list("id", "locale")[:200]
    )

    for certificate_id, locale in due_rows:
        safe_locale = locale if locale in EMAIL_LOCALES else "ru"
        send_certificate_to_recipient.delay(str(certificate_id), safe_locale)

    if due_rows:
        logger.info("send_due_certificates: enqueued=%s", len(due_rows))

    return len(due_rows)


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_jitter=True, max_retries=5)
def send_certificate_to_recipient(self, certificate_id: str, locale: str = "ru") -> None:
    with transaction.atomic():
        certificate = (
            Certificate.objects.select_for_update().get(id=certificate_id)
        )

        logger.info(
            "send_certificate_to_recipient: start public_id=%s valid_from=%s locale=%s",
            certificate.public_id,
            format_valid_from(certificate.valid_from),
            certificate.locale,
        )

        if certificate.recipient_email_sent_at is not None:
            logger.info(
                "send_certificate_to_recipient: skip_already_sent public_id=%s",
                certificate.public_id,
            )
            return

        recipient_email = (certificate.recipient_email or "").strip()
        if not recipient_email:
            recipient_email = (certificate.buyer_email or "").strip()

        logger.info(
            "send_certificate_to_recipient: resolved_recipient public_id=%s to=%s",
            certificate.public_id,
            redact_email(recipient_email),
        )

        # Локаль письма/вложения фиксируется на момент покупки.
        safe_locale = certificate.locale if certificate.locale in EMAIL_LOCALES else "ru"

        url = build_certificate_url(str(certificate.public_id), safe_locale)
        experience_title = pick_certificate_experience_title(certificate, safe_locale)
        context = build_recipient_email_context(
            certificate=certificate,
            locale=safe_locale,
            url=url,
            experience_title=experience_title,
        )
        rendered = render_email_template(
            kind="recipient_certificate",
            locale=safe_locale,
            context=context,
        )

        pdf_bytes = get_or_create_email_pdf_artifact(
            certificate=certificate,
            locale=safe_locale,
            purpose="recipient_email_attachment",
        )

        email = EmailMessage(
            subject=rendered["subject"],
            body=rendered["body"],
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@expera.ge"),
            to=[recipient_email],
        )
        email.attach(
            filename=f"expera-certificate-{certificate.public_id}-{safe_locale}.pdf",
            content=pdf_bytes,
            mimetype="application/pdf",
        )
        email.send(fail_silently=False)

        logger.info(
            "send_certificate_to_recipient: sent public_id=%s to=%s",
            certificate.public_id,
            redact_email(recipient_email),
        )

        certificate.recipient_email_sent_at = timezone.now()
        certificate.save(update_fields=["recipient_email_sent_at", "updated_at"])


def _pre_expiry_enabled() -> bool:
    return bool(getattr(settings, "CERTIFICATE_PRE_EXPIRY_ENABLED", False))


@shared_task
def send_pre_expiry_certificates() -> int:
    """Ежедневный скан: ставит в очередь письма-напоминания о скором истечении.

    Гейт на CERTIFICATE_PRE_EXPIRY_ENABLED. Берёт сертификаты, срок действия
    которых истекает в ближайшие CERTIFICATE_PRE_EXPIRY_DAYS дней, ещё не
    использованные (balance > 0), не возвращённые и без ранее отправленного
    напоминания. Отправка — только Получателю, без вложений.
    """

    if not _pre_expiry_enabled():
        return 0

    now = timezone.now()
    days = int(getattr(settings, "CERTIFICATE_PRE_EXPIRY_DAYS", 30))
    threshold = now + timedelta(days=days)

    due_rows = list(
        Certificate.objects.filter(
            pre_expiry_email_sent_at__isnull=True,
            refunded_at__isnull=True,
            expires_at__gt=now,
            expires_at__lte=threshold,
            balance_gel__gt=0,
        )
        .order_by("expires_at")
        .values_list("id", "locale")[:200]
    )

    for certificate_id, locale in due_rows:
        safe_locale = locale if locale in EMAIL_LOCALES else "ru"
        send_pre_expiry_certificate_to_recipient.delay(str(certificate_id), safe_locale)

    if due_rows:
        logger.info("send_pre_expiry_certificates: enqueued=%s", len(due_rows))

    return len(due_rows)


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_jitter=True, max_retries=5)
def send_pre_expiry_certificate_to_recipient(self, certificate_id: str, locale: str = "ru") -> None:
    if not _pre_expiry_enabled():
        return

    with transaction.atomic():
        certificate = Certificate.objects.select_for_update().get(id=certificate_id)

        if certificate.pre_expiry_email_sent_at is not None:
            logger.info(
                "send_pre_expiry_certificate: skip_already_sent public_id=%s",
                certificate.public_id,
            )
            return

        # Защита от гонок: не слать по возвращённым / использованным / уже истёкшим.
        if (
            certificate.refunded_at is not None
            or certificate.balance_gel <= 0
            or certificate.is_expired
        ):
            logger.info(
                "send_pre_expiry_certificate: skip_not_eligible public_id=%s",
                certificate.public_id,
            )
            return

        recipient_email = (certificate.recipient_email or "").strip()
        if not recipient_email:
            recipient_email = (certificate.buyer_email or "").strip()
        if not recipient_email:
            logger.warning(
                "send_pre_expiry_certificate: no_recipient public_id=%s",
                certificate.public_id,
            )
            return

        safe_locale = certificate.locale if certificate.locale in EMAIL_LOCALES else "ru"
        context = build_pre_expiry_email_context(certificate=certificate, locale=safe_locale)
        rendered = render_email_template(
            kind="pre_expiry_certificate",
            locale=safe_locale,
            context=context,
        )

        email = EmailMessage(
            subject=rendered["subject"],
            body=rendered["body"],
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@expera.ge"),
            to=[recipient_email],
        )
        email.send(fail_silently=False)

        logger.info(
            "send_pre_expiry_certificate: sent public_id=%s to=%s",
            certificate.public_id,
            redact_email(recipient_email),
        )

        certificate.pre_expiry_email_sent_at = timezone.now()
        certificate.save(update_fields=["pre_expiry_email_sent_at", "updated_at"])


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_jitter=True, max_retries=5)
def send_certificate_copy_to_buyer(self, certificate_id: str, locale: str = "ru") -> None:
    with transaction.atomic():
        certificate = Certificate.objects.select_for_update().get(id=certificate_id)

        logger.info(
            "send_certificate_copy_to_buyer: start public_id=%s valid_from=%s locale=%s",
            certificate.public_id,
            format_valid_from(certificate.valid_from),
            certificate.locale,
        )

        if certificate.buyer_email_sent_at is not None:
            logger.info(
                "send_certificate_copy_to_buyer: skip_already_sent public_id=%s",
                certificate.public_id,
            )
            return

        buyer_email = (certificate.buyer_email or "").strip()
        if not buyer_email:
            logger.info(
                "send_certificate_copy_to_buyer: skip_no_buyer_email public_id=%s",
                certificate.public_id,
            )
            return

        logger.info(
            "send_certificate_copy_to_buyer: resolved_buyer public_id=%s to=%s",
            certificate.public_id,
            redact_email(buyer_email),
        )

        # Локаль письма/вложения фиксируется на момент покупки.
        safe_locale = certificate.locale if certificate.locale in EMAIL_LOCALES else "ru"

        url = build_certificate_url(str(certificate.public_id), safe_locale)
        rendered = render_email_template(
            kind="buyer_certificate",
            locale=safe_locale,
            context=build_buyer_email_context(
                certificate=certificate,
                locale=safe_locale,
                url=url,
            ),
        )

        pdf_bytes = get_or_create_email_pdf_artifact(
            certificate=certificate,
            locale=safe_locale,
            purpose="buyer_email_attachment",
        )
        invoice_pdf_bytes = get_or_create_buyer_invoice_pdf(
            certificate=certificate,
            locale=safe_locale,
        )

        email = EmailMessage(
            subject=rendered["subject"],
            body=rendered["body"],
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@expera.ge"),
            to=[buyer_email],
        )
        email.attach(
            filename=f"expera-certificate-{certificate.public_id}-{safe_locale}.pdf",
            content=pdf_bytes,
            mimetype="application/pdf",
        )
        email.attach(
            filename=f"expera-invoice-{certificate.public_id}-{safe_locale}.pdf",
            content=invoice_pdf_bytes,
            mimetype="application/pdf",
        )
        email.send(fail_silently=False)

        logger.info(
            "send_certificate_copy_to_buyer: sent public_id=%s to=%s",
            certificate.public_id,
            redact_email(buyer_email),
        )

        certificate.buyer_email_sent_at = timezone.now()
        certificate.save(update_fields=["buyer_email_sent_at", "updated_at"])


# ---------------------------------------------------------------------------
# Операционные уведомления оператору платформы
#
# Письма уходят на settings.OPS_NOTIFY_TO при ключевых событиях жизненного
# цикла сертификата: покупка, активация, подтверждение брони, оказание услуги
# и неявка. Это internal-уведомления (всегда на русском) для оператора, а не
# клиентские письма — поэтому без EmailTemplate/i18n. Если OPS_NOTIFY_TO пуст,
# отправка пропускается (как у контактной формы).
# ---------------------------------------------------------------------------

# Человекочитаемые метки событий активации (для темы и тела письма).
_OPS_ACTIVATION_EVENT_LABELS: dict[str, str] = {
    "activated": "Активация сертификата",
    "booking_confirmed": "Бронирование подтверждено",
    "reschedule": "Бронь перенесена",
    "redeemed": "Услуга оказана",
    "no_show": "Неявка (no-show)",
}


def _experience_title_ru(experience) -> str:
    """Название услуги для оператора (русская версия, fallback на базовый title)."""

    if experience is None:
        return ""
    return (getattr(experience, "title_ru", "") or getattr(experience, "title", "") or "").strip()


def _send_ops_email(*, subject: str, body: str) -> None:
    """Отправляет операционное письмо оператору на settings.OPS_NOTIFY_TO."""

    recipients = list(getattr(settings, "OPS_NOTIFY_TO", []) or [])
    if not recipients:
        logger.warning("ops_notification: skip_no_recipients subject=%s", subject)
        return

    send_mail(
        subject=subject,
        message=body,
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@expera.ge"),
        recipient_list=recipients,
        fail_silently=False,
    )


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_jitter=True, max_retries=3)
def notify_ops_certificate_purchased(self, certificate_id: str, locale: str = "ru") -> None:
    """Уведомляет оператора об оплаченной покупке нового сертификата."""

    certificate = Certificate.objects.select_related("gifted_experience").get(id=certificate_id)
    title = _experience_title_ru(certificate.gifted_experience) or pick_certificate_experience_title(certificate, "ru")

    body = (
        "Оплачен и создан новый подарочный сертификат.\n"
        "\n"
        f"Сертификат: {certificate.short_code}\n"
        f"Услуга: {title or '-'}\n"
        f"Стоимость услуги: {certificate.initial_amount_gel} ₾\n"
        f"Покупатель: {certificate.buyer_email or '-'}\n"
        f"Получатель: {certificate.recipient_email or '-'}\n"
        f"Действует с: {format_valid_from(certificate.valid_from)}\n"
        f"Истекает: {format_valid_from(certificate.expires_at)}\n"
    )
    _send_ops_email(
        subject=f"[Expera] Покупка сертификата {certificate.short_code}",
        body=body,
    )
    logger.info("notify_ops_certificate_purchased: sent short_code=%s", certificate.short_code)


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_jitter=True, max_retries=3)
def notify_ops_activation_event(self, activation_id: str, event: str) -> None:
    """Уведомляет оператора о событии активации.

    event ∈ {activated, booking_confirmed, redeemed, no_show}. Для оказания
    услуги и неявки добавляет блок с реквизитами выплаты партнёру.
    """

    # Локальный импорт: tasks подключается Celery до полной инициализации app.
    from certificates.models import CertificateActivation

    label = _OPS_ACTIVATION_EVENT_LABELS.get(event, event)
    activation = (
        CertificateActivation.objects
        .select_related("certificate", "experience", "experience__partner", "no_show_reason")
        .get(id=activation_id)
    )
    certificate = activation.certificate
    experience = activation.experience
    partner = getattr(experience, "partner", None)

    lines = [
        f"Событие: {label}.",
        "",
        f"Сертификат: {certificate.short_code}",
        f"Услуга: {_experience_title_ru(experience) or '-'}",
        f"Код погашения: {activation.redemption_code}",
        f"Цена услуги: {activation.locked_price_gel} ₾",
    ]
    if partner is not None:
        lines.append(f"Партнёр: {partner.name}")
    if activation.booking_date:
        lines.append(f"Дата проведения: {format_valid_from(activation.booking_date)}")

    if event == "no_show":
        if activation.no_show_reason is not None:
            lines.append(f"Причина неявки: {activation.no_show_reason}")
        if activation.no_show_comment:
            lines.append(f"Комментарий: {activation.no_show_comment}")

    # Для финализирующих событий — блок выплаты партнёру.
    if event in {"redeemed", "no_show"} and partner is not None:
        lines.extend([
            "",
            "Выплата партнёру:",
            f"  Статус: {activation.get_partner_payout_status_display()}",
            f"  Сумма: {activation.locked_price_gel} ₾",
            f"  Счёт: {getattr(partner, 'account_number', '') or '-'}",
            f"  Комиссия платформы: {getattr(partner, 'commission_rate', '') or '-'}%",
        ])

    body = "\n".join(lines) + "\n"
    _send_ops_email(
        subject=f"[Expera] {label}: {certificate.short_code}",
        body=body,
    )
    logger.info(
        "notify_ops_activation_event: sent event=%s short_code=%s",
        event,
        certificate.short_code,
    )


def enqueue_ops_certificate_purchased(certificate_id, locale: str = "ru") -> None:
    """Безопасно ставит в очередь уведомление о покупке.

    Сбой брокера/постановки в очередь не должен ломать основной флоу покупки,
    поэтому ошибки только логируем.
    """

    try:
        notify_ops_certificate_purchased.delay(str(certificate_id), locale)
    except Exception:
        logger.exception(
            "enqueue_ops_certificate_purchased failed certificate_id=%s",
            certificate_id,
        )


def enqueue_ops_activation_event(activation_id, event: str) -> None:
    """Безопасно ставит в очередь уведомление о событии активации.

    Сбой брокера/постановки в очередь не должен ломать основной флоу
    (активация/подтверждение/погашение партнёром), поэтому ошибки только логируем.
    """

    try:
        notify_ops_activation_event.delay(str(activation_id), event)
    except Exception:
        logger.exception(
            "enqueue_ops_activation_event failed event=%s activation_id=%s",
            event,
            activation_id,
        )

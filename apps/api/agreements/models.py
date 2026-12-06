from __future__ import annotations

import os
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


# ---------- Singleton-профиль оператора (платформы) ----------

def operator_signature_upload_to(instance, filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower() or ".png"
    uid = uuid.uuid4().hex[:8]
    return f"operator/signature/{uid}{ext}"


class OperatorProfile(models.Model):
    """Singleton-профиль платформы (для подписи договоров).

    `legal_name` — юридическое имя физлица/ИП (отображается как «Operator/IE»
    в договоре и письмах).
    `platform_name` — публичное название платформы/бренда («Expera»).
    Эти два значения подставляются в шаблоны как раздельные плейсхолдеры
    `{{ operator_legal_name }}` и `{{ platform_name }}`.

    Сами тексты пунктов договора редактируются в Agreements → Шаблоны договоров
    (один шаблон на каждый язык). В тексте можно использовать плейсхолдеры:
    {{ operator_legal_name }}, {{ platform_name }}, {{ operator_email }},
    {{ operator_phone }}, {{ operator_tax_id }}, {{ operator_address }},
    {{ partner_legal_name }}, {{ partner_tax_id }}, {{ partner_name }},
    {{ partner_position }}, {{ company_name }}, {{ commission_percent }},
    {{ date }}, {{ term_label }}, {{ notice_period_label }}.
    """

    legal_name = models.CharField(
        "Юридическое имя (ИП / физ.лицо)",
        max_length=200,
        default="Maxim Lukyanovich",
        help_text=(
            "ФИО предпринимателя — сторона договора и получатель платежа в инвойсе. "
            "Заполняется на всех трёх языках; организационно-правовую форму "
            "(«ИП» / «Individual Entrepreneur») добавляет сам документ."
        ),
    )
    platform_name = models.CharField(
        "Название платформы",
        max_length=120,
        default="Expera",
        help_text="Бренд платформы — подставляется в шаблоны как {{ platform_name }}.",
    )
    email = models.CharField("Email", max_length=200, blank=True, default="partners@expera.ge")
    phone = models.CharField("Телефон", max_length=50, blank=True, default="+995 555 697 133")
    tax_id = models.CharField(
        "Идентификационный номер",
        max_length=64,
        help_text=(
            "Идентификационный номер оператора в реестре предпринимателей. Обязательное "
            "поле — выводится в разделе «Стороны» договора, в инвойсе и в блоке "
            "подписей. Держите в соответствии с "
            "NEXT_PUBLIC_LEGAL_TAX_ID (реквизиты на сайте)."
        ),
    )
    personal_id = models.CharField(
        "Персональный номер",
        max_length=64,
        blank=True,
        help_text=(
            "Персональный номер физлица из ID-карты. Справочное поле: в договоре, "
            "инвойсе и блоке подписей не выводится. Опционально."
        ),
    )
    address = models.CharField(
        "Юридический адрес",
        max_length=300,
        blank=True,
        default="Грузия, Тбилиси, Дидубский район, улица Мурмана Лебанидзе, № 10, этаж 1, квартира № 3",
        help_text=(
            "Зарегистрированный адрес оператора — выводится в договоре как "
            "{{ operator_address }} и в инвойсе. Заполняется на всех трёх языках. "
            "Держите в соответствии с NEXT_PUBLIC_LEGAL_ADDRESS_* (реквизиты на сайте)."
        ),
    )
    # Срок действия договора (в месяцах) — на фронте/в PDF форматируется в
    # «1 год / 12 months / 1 წელი» по языку шаблона.
    agreement_term_months = models.PositiveIntegerField(
        "Срок действия договора (мес.)",
        default=12,
        help_text=(
            "Целое число месяцев. Подставляется в шаблон как {{ term_label }} "
            "(автоматически: 12 → «1 год / 1 year / 1 წელი», 24 → «2 года» и т.д.)."
        ),
    )
    agreement_notice_period_days = models.PositiveIntegerField(
        "Срок уведомления о расторжении (дни)",
        null=True,
        blank=True,
        default=30,
        help_text=(
            "Опционально. Подставляется как {{ notice_period_label }}. "
            "Если оставить пустым (или 0) — в шаблоне останется только "
            "формулировка «заранее», без конкретного числа дней."
        ),
    )
    signature = models.ImageField(
        "Графическая подпись",
        upload_to=operator_signature_upload_to,
        blank=True,
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Профиль оператора"
        verbose_name_plural = "Профиль оператора"

    def __str__(self) -> str:
        return self.legal_name or "Operator"

    def save(self, *args, **kwargs):
        # Singleton: всегда один экземпляр.
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        # Запрещаем удаление singleton-записи.
        return

    @classmethod
    def get_solo(cls) -> "OperatorProfile":
        instance, _ = cls.objects.get_or_create(pk=1)
        return instance

    def localized(self, field: str, language: str) -> str:
        """Значение переводимого поля на нужном языке.

        Договор рендерится сразу в трёх языках, а инвойс — в локали покупателя,
        поэтому полагаться на активную локаль процесса нельзя: берём перевод
        явно, с откатом на общее значение поля.
        """
        value = getattr(self, f"{field}_{language}", "") or getattr(self, field, "") or ""
        return value.strip()


# ---------- Шаблон договора ----------

class AgreementLanguage(models.TextChoices):
    """Языки договора. EN — каноничный (юридическая версия), RU/KA — вспомогательные."""

    EN = "en", "English"
    RU = "ru", "Русский"
    KA = "ka", "ქართული"


DEFAULT_AGREEMENT_TEMPLATE_NAME = "default"


class AgreementTemplate(models.Model):
    """Шаблон договора (markdown с плейсхолдерами).

    Поддерживаются плейсхолдеры:
      {{ partner_name }}, {{ company_name }}, {{ commission_percent }},
      {{ date }}, {{ operator_name }}, {{ operator_email }}, {{ operator_phone }}.

    Шаблоны группируются по `name` — это позволяет держать несколько наборов
    шаблонов (например, «default» и отдельные комплекты под партнёров с
    особыми условиями). На каждую пару (name, language) должна быть ровно
    одна активная запись (is_active=True).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.SlugField(
        "Имя набора",
        max_length=64,
        default=DEFAULT_AGREEMENT_TEMPLATE_NAME,
        db_index=True,
        help_text=(
            "Идентификатор набора шаблонов (например, «default» или «partner-x»). "
            "При выпуске соглашения подбираются активные шаблоны нужного языка "
            "именно из выбранного набора."
        ),
    )
    label = models.CharField(
        "Отображаемое название",
        max_length=200,
        blank=True,
        help_text="Человекочитаемое название набора. Показывается в списках админки.",
    )
    language = models.CharField("Язык", max_length=4, choices=AgreementLanguage.choices)
    version = models.PositiveIntegerField("Версия", default=1)
    content = models.TextField("Содержимое (markdown)")
    is_active = models.BooleanField("Активна", default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Шаблон договора"
        verbose_name_plural = "Шаблоны договоров"
        ordering = ["name", "language", "-version"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "language", "version"],
                name="agreement_template_unique_name_lang_version",
            ),
        ]

    def __str__(self) -> str:
        active = " (active)" if self.is_active else ""
        return f"{self.name}/{self.get_language_display()} v{self.version}{active}"

    def clean(self):
        if self.is_active:
            qs = AgreementTemplate.objects.filter(
                name=self.name,
                language=self.language,
                is_active=True,
            )
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError(
                    {
                        "is_active": (
                            "Уже есть активный шаблон с таким же именем набора и языком. "
                            "Деактивируйте его сначала."
                        )
                    }
                )

    @classmethod
    def get_active(
        cls,
        language: str,
        name: str = DEFAULT_AGREEMENT_TEMPLATE_NAME,
    ) -> "AgreementTemplate | None":
        return cls.objects.filter(name=name, language=language, is_active=True).first()


# ---------- Инстанс соглашения (с токеном) ----------

def signature_image_upload_to(instance, filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower() or ".png"
    uid = uuid.uuid4().hex[:8]
    return f"agreements/signatures/{uid}{ext}"


def signed_pdf_upload_to(instance, filename: str) -> str:
    uid = uuid.uuid4().hex[:8]
    return f"agreements/signed/{uid}.pdf"


def pretty_pdf_filename(agreement) -> str:
    """Имя для скачиваемого/прикрепляемого PDF, человекочитаемое и стабильное.

    Шаблон: `expera-agreement-{company-slug}-{partner-slug}-{YYYY-MM-DD}.pdf`.
    Любая часть пропускается, если соответствующее поле пустое или после
    `slugify` оказалось пустым (имя только не-ASCII символами). Если оба
    компонента пусты — fallback на короткий префикс UUID, чтобы имя
    оставалось уникальным.
    """
    from django.utils.text import slugify  # late import: model module loads early

    company = (agreement.signed_company_name or agreement.company_name or "").strip()
    # Сторона договора — юридическое наименование; имя подписанта опционально и
    # у ИП вовсе не заполняется, поэтому оно только запасной вариант.
    partner = (
        agreement.signed_partner_legal_name
        or agreement.partner_legal_name
        or agreement.signed_partner_name
        or agreement.partner_name
        or ""
    ).strip()
    company_slug = slugify(company)
    partner_slug = slugify(partner)

    parts = ["expera-agreement"]
    if company_slug:
        parts.append(company_slug)
    if partner_slug:
        parts.append(partner_slug)
    if not company_slug and not partner_slug:
        parts.append(str(agreement.pk)[:8])

    when = agreement.signed_at or timezone.now()
    parts.append(when.strftime("%Y-%m-%d"))
    return "-".join(parts) + ".pdf"


class AgreementStatus(models.TextChoices):
    DRAFT = "draft", "Черновик"
    SIGNED = "signed", "Подписан"


class PartnerAgreement(models.Model):
    """Инстанс партнёрского соглашения с токеном для подписания.

    Создаётся админом из страницы Partner; партнёр получает ссылку
    `/partner/sign/{raw_token}` и подписывает договор онлайн.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Ссылка на каталожного партнёра (опционально — не обязательно создан заранее).
    partner = models.ForeignKey(
        "catalog.Partner",
        on_delete=models.PROTECT,
        related_name="agreements",
        null=True,
        blank=True,
    )

    # Имя набора шаблонов, использованное при выпуске соглашения.
    # FK ниже фиксируют конкретные версии — это поле нужно, чтобы видеть,
    # какой именно «комплект» использован, и фильтровать по нему в админке.
    template_name = models.SlugField(
        "Имя набора шаблонов",
        max_length=64,
        default=DEFAULT_AGREEMENT_TEMPLATE_NAME,
        db_index=True,
    )

    template_en = models.ForeignKey(
        AgreementTemplate,
        on_delete=models.PROTECT,
        related_name="+",
    )
    template_ru = models.ForeignKey(
        AgreementTemplate,
        on_delete=models.PROTECT,
        related_name="+",
        null=True,
        blank=True,
    )
    template_ka = models.ForeignKey(
        AgreementTemplate,
        on_delete=models.PROTECT,
        related_name="+",
        null=True,
        blank=True,
    )

    # Токен — uniquely random 64-char URL-safe строка.
    # Хеширование избыточно для long-lived ссылок: токен генерируется через
    # secrets.token_urlsafe(48) и неугадываем; админ видит ссылку напрямую.
    token = models.CharField(max_length=128, unique=True, db_index=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    # Prefilled поля (могут быть отредактированы партнёром при подписании).
    partner_legal_name = models.CharField(
        "Юридическое наименование / ФИО ИП",
        max_length=255,
        blank=True,
        help_text=(
            "Сторона договора: полное юридическое наименование компании или ФИО "
            "индивидуального предпринимателя. Доступно в шаблоне как "
            "`{{ partner_legal_name }}`. Партнёр обязан заполнить его при подписании."
        ),
    )
    partner_tax_id = models.CharField(
        "Идентификационный номер",
        max_length=64,
        blank=True,
        help_text=(
            "Идентификационный номер компании или ИП — как в выписке из реестра "
            "предпринимателей. "
            "Доступно в шаблоне как `{{ partner_tax_id }}`. Партнёр обязан заполнить "
            "его при подписании."
        ),
    )
    partner_legal_address = models.CharField(
        "Юридический адрес",
        max_length=255,
        blank=True,
        help_text=(
            "Адрес регистрации компании или ИП — как в выписке из реестра. "
            "В текст договора не входит (стороны идентифицируются наименованием и "
            "идентификационным номером); при подписании сохраняется в карточку "
            "партнёра и показывается покупателям в блоке «Данные продавца»."
        ),
    )
    partner_name = models.CharField(
        "Имя подписанта",
        max_length=200,
        blank=True,
        help_text=(
            "Заполняется, только если договор подписывает представитель компании, а не "
            "сам партнёр. Доступно в шаблоне как `{{ partner_name }}`; если пусто — в "
            "блоке подписи используется юридическое наименование."
        ),
    )
    company_name = models.CharField("Компания / бренд", max_length=200, blank=True)
    email = models.EmailField("Email", blank=True)
    commission_percent = models.CharField("Комиссия (%)", max_length=20, blank=True)
    partner_position = models.CharField(
        "Должность подписанта",
        max_length=120,
        blank=True,
        help_text=(
            "Доступно в шаблоне как `{{ partner_position }}`. По умолчанию пусто; "
            "оператор может заполнить вручную в админке до подписания."
        ),
    )

    # Условия договора per-instance: при создании копируются из OperatorProfile,
    # но могут быть отредактированы для конкретного партнёра.
    term_months = models.PositiveIntegerField(
        "Срок действия договора (мес.)",
        default=12,
        help_text=(
            "Подставляется в шаблон как {{ term_label }}. "
            "12 → «1 год / 1 year / 1 წელი» (форматируется по языку шаблона)."
        ),
    )
    notice_period_days = models.PositiveIntegerField(
        "Срок уведомления о расторжении (дни)",
        null=True,
        blank=True,
        default=30,
        help_text=(
            "Опционально. Если задан — выводится в шаблоне как уточнение "
            "(«не менее чем за {{ notice_period_label }}»). "
            "Если оставить пустым (или 0) — в тексте останется только "
            "формулировка «заранее»."
        ),
    )

    city = models.ForeignKey(
        "catalog.City",
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name="Город подписания",
        null=True,
        blank=True,
        help_text=(
            "Выбирается из справочника городов. Slug отдаётся фронту, "
            "там подставляется локализованное имя через `catalog.city.<slug>` "
            "из `messages/{locale}.json`. В PDF используется `City.title` как есть."
        ),
    )

    # Финальные snapshot-данные (фиксируются при подписании).
    signed_partner_legal_name = models.CharField(max_length=255, blank=True)
    signed_partner_tax_id = models.CharField(max_length=64, blank=True)
    signed_partner_legal_address = models.CharField(max_length=255, blank=True)
    signed_partner_name = models.CharField(max_length=200, blank=True)
    signed_company_name = models.CharField(max_length=200, blank=True)
    signed_partner_position = models.CharField(max_length=120, blank=True)
    signed_email = models.EmailField(blank=True)
    signed_at = models.DateTimeField(null=True, blank=True)
    signed_ip = models.GenericIPAddressField(null=True, blank=True)
    signed_user_agent = models.CharField(max_length=512, blank=True)

    signature_image = models.ImageField(
        "Подпись партнёра",
        upload_to=signature_image_upload_to,
        blank=True,
    )
    snapshot_content = models.TextField(
        "Финальный текст EN (snapshot)",
        blank=True,
        help_text="Финальный английский markdown с подставленными значениями на момент подписания.",
    )
    snapshot_content_ru = models.TextField(
        "Финальный текст RU (snapshot)",
        blank=True,
        help_text="Финальный русский markdown с подставленными значениями на момент подписания.",
    )
    snapshot_content_ka = models.TextField(
        "Финальный текст KA (snapshot)",
        blank=True,
        help_text="Финальный грузинский markdown с подставленными значениями на момент подписания.",
    )
    signed_pdf = models.FileField(
        "Подписанный PDF",
        upload_to=signed_pdf_upload_to,
        blank=True,
    )

    status = models.CharField(
        "Статус",
        max_length=16,
        choices=AgreementStatus.choices,
        default=AgreementStatus.DRAFT,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Партнёрское соглашение"
        verbose_name_plural = "Партнёрские соглашения"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        suffix = " (signed)" if self.status == AgreementStatus.SIGNED else ""
        return f"{self.partner_name or self.id}{suffix}"

    @property
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return self.expires_at <= timezone.now()

    @property
    def is_signed(self) -> bool:
        return self.status == AgreementStatus.SIGNED

    # ----- Token API -----

    @property
    def sign_url_path(self) -> str:
        """Относительный путь страницы подписания (без домена и локали)."""
        if not self.token:
            return ""
        return f"/partner/sign/{self.token}"

    @classmethod
    def issue(
        cls,
        *,
        partner=None,
        partner_legal_name: str = "",
        partner_tax_id: str = "",
        partner_legal_address: str = "",
        partner_name: str = "",
        company_name: str = "",
        email: str = "",
        commission_percent: str = "",
        term_months: int | None = None,
        notice_period_days: int | None = None,
        city=None,
        partner_position: str = "",
        template_en: AgreementTemplate | None = None,
        template_ru: AgreementTemplate | None = None,
        template_ka: AgreementTemplate | None = None,
        template_name: str = DEFAULT_AGREEMENT_TEMPLATE_NAME,
        ttl_days: int | None = None,
    ) -> tuple["PartnerAgreement", str]:
        """Создаёт черновик соглашения и возвращает (instance, raw_token).

        Условия договора (term_months, notice_period_days, commission_percent):
        если не переданы — копируются из OperatorProfile / дефолт «15».

        `city` при отсутствии берётся из карточки партнёра (`catalog.Partner.city`).

        `template_name` определяет набор, из которого подтягиваются активные
        шаблоны для каждого языка. По умолчанию — «default».
        """
        resolved_name = (template_name or DEFAULT_AGREEMENT_TEMPLATE_NAME).strip() or DEFAULT_AGREEMENT_TEMPLATE_NAME
        if template_en is None:
            template_en = AgreementTemplate.get_active(AgreementLanguage.EN, name=resolved_name)
        if template_ru is None:
            template_ru = AgreementTemplate.get_active(AgreementLanguage.RU, name=resolved_name)
        if template_ka is None:
            template_ka = AgreementTemplate.get_active(AgreementLanguage.KA, name=resolved_name)
        if template_en is None:
            raise ValueError(
                f"Нет активного EN-шаблона договора в наборе «{resolved_name}». "
                "Создайте его в админке."
            )

        operator = OperatorProfile.get_solo()
        # Комиссия: явно переданная → комиссия партнёра (catalog.Partner.commission_rate) → дефолт «15».
        resolved_commission = (commission_percent or "").strip()
        if not resolved_commission and partner is not None:
            resolved_commission = (getattr(partner, "commission_rate", "") or "").strip()
        if not resolved_commission:
            resolved_commission = "15"
        # Город подписания: явно переданный → город партнёра (catalog.Partner.city).
        # Оператор может изменить его в карточке соглашения до подписания.
        if city is None and partner is not None:
            city = getattr(partner, "city", None)
        resolved_term = int(term_months) if term_months is not None else int(operator.agreement_term_months or 12)
        resolved_notice = (
            int(notice_period_days) if notice_period_days is not None
            else int(operator.agreement_notice_period_days or 30)
        )

        raw_token = secrets.token_urlsafe(48)

        ttl = ttl_days if ttl_days is not None else int(getattr(settings, "PARTNER_ACCESS_TOKEN_TTL_DAYS", 60))
        expires_at = timezone.now() + timedelta(days=ttl) if ttl > 0 else None

        agreement = cls.objects.create(
            partner=partner,
            partner_legal_name=partner_legal_name,
            partner_tax_id=partner_tax_id,
            partner_legal_address=partner_legal_address,
            partner_name=partner_name,
            company_name=company_name,
            email=email,
            commission_percent=resolved_commission,
            term_months=resolved_term,
            notice_period_days=resolved_notice,
            city=city,
            partner_position=(partner_position or "").strip(),
            template_name=resolved_name,
            template_en=template_en,
            template_ru=template_ru,
            template_ka=template_ka,
            token=raw_token,
            expires_at=expires_at,
        )
        return agreement, raw_token

    @classmethod
    def resolve_token(cls, raw_token: str) -> "PartnerAgreement | None":
        """Находит соглашение по raw_token (точное соответствие)."""
        if not raw_token:
            return None
        return cls.objects.filter(token=raw_token).first()

    def regenerate_token(self, *, ttl_days: int | None = None) -> str:
        """Перевыпускает токен: старая ссылка перестаёт работать, возвращает новый raw_token."""
        if self.is_signed:
            raise ValueError("Нельзя перевыпустить ссылку для уже подписанного соглашения.")

        self.token = secrets.token_urlsafe(48)

        ttl = ttl_days if ttl_days is not None else int(getattr(settings, "PARTNER_ACCESS_TOKEN_TTL_DAYS", 60))
        self.expires_at = timezone.now() + timedelta(days=ttl) if ttl > 0 else None

        self.save(update_fields=["token", "expires_at", "updated_at"])
        return self.token


# ---------- Лог событий ----------

class AgreementEventLog(models.Model):
    agreement = models.ForeignKey(
        PartnerAgreement,
        on_delete=models.CASCADE,
        related_name="events",
        null=True,
        blank=True,
    )
    action = models.CharField(max_length=64)  # viewed | preview | signed | download | email_sent
    result = models.CharField(max_length=32)  # success | error | invalid_token | already_signed
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Событие соглашения"
        verbose_name_plural = "События соглашений"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.action}/{self.result} @ {self.created_at:%Y-%m-%d %H:%M}"

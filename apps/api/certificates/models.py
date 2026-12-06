import hashlib
import os
import random
import secrets
import uuid
from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare

from catalog.models import Experience, ExperienceOption


def partner_payout_receipt_upload_to(instance, filename):
    """Путь квитанции о выплате партнёру: partners/payout-receipts/{activation_id}/{uuid8}.{ext}"""
    ext = os.path.splitext(filename)[1].lower()
    uid = uuid.uuid4().hex[:8]
    return f"partners/payout-receipts/{instance.id}/{uid}{ext}"


class CertificateActivationStatus(models.TextChoices):
    ACTIVATED = "activated", "Activated"
    BOOKING_CONFIRMED = "booking_confirmed", "Booking confirmed"
    BOOKING_DECLINED = "booking_declined", "Booking declined"
    REDEEMED = "redeemed", "Redeemed"
    NO_SHOW = "no_show", "No show"
    CANCELLED = "cancelled", "Cancelled"


class CertificateActivationDisputeStatus(models.TextChoices):
    OPEN = "open", "Open"
    IN_REVIEW = "in_review", "In review"
    RESOLVED = "resolved", "Resolved"


class PartnerPayoutStatus(models.TextChoices):
    NOT_DUE = "not_due", "Not due"
    DUE = "due", "Due"
    PAID = "paid", "Paid"
    HOLD = "hold", "Hold"


class Certificate(models.Model):
    """Сертификат — ключевая сущность.

    Важно:
    - `public_id` используется для секретной ссылки.
    - `gifted_experience` — услуга, выбранная при покупке (для подарочного эффекта).
    - `selected_experience` — текущий выбор для следующей активации (UI-шаг выбора услуги).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    # Короткий человекочитаемый номер сертификата (формат `EX-123456`, 6 случайных цифр).
    # Используется в UI, PDF, инвойсе и форме обращений — в отличие от `public_id` можно
    # открыто показывать, диктовать по телефону и вставлять в документы. Ссылка на сертификат
    # всё равно строится на `public_id`, чтобы её нельзя было подобрать перебором.
    short_code = models.CharField(max_length=16, unique=True, editable=False, db_index=True)

    initial_amount_gel = models.DecimalField(max_digits=10, decimal_places=2)
    balance_gel = models.DecimalField(max_digits=10, decimal_places=2)

    # Дата и время начала действия сертификата (опционально задаётся при покупке).
    # Срок действия (expires_at) считается от этого момента.
    valid_from = models.DateTimeField(default=timezone.now)

    expires_at = models.DateTimeField()

    gifted_experience = models.ForeignKey(
        Experience,
        on_delete=models.PROTECT,
        related_name="gifted_certificates",
        null=True,
        blank=True,
    )
    selected_experience = models.ForeignKey(
        Experience,
        on_delete=models.PROTECT,
        related_name="selected_by_certificates",
        null=True,
        blank=True,
    )
    selected_experience_option = models.ForeignKey(
        ExperienceOption,
        on_delete=models.PROTECT,
        related_name="selected_by_certificates",
        null=True,
        blank=True,
    )
    gifted_experience_was_replaced = models.BooleanField(default=False)

    # Snapshot подаренной услуги на момент покупки.
    # Нужно, чтобы PDF/письма/сертификат не менялись задним числом,
    # если услугу отредактируют после покупки.
    gifted_experience_title_i18n = models.JSONField(default=dict, blank=True)
    gifted_experience_short_description_i18n = models.JSONField(default=dict, blank=True)
    gifted_experience_cover_image_url = models.URLField(blank=True)

    # Snapshot выбранной услуги (для следующей активации) на момент выбора.
    # Нужен, чтобы PDF и вложения в email соответствовали текущему выбору,
    # но при этом не зависели от live-данных услуг (админских правок) задним числом.
    # При покупке инициализируется значениями подаренной услуги.
    selected_experience_title_i18n = models.JSONField(default=dict, blank=True)
    selected_experience_short_description_i18n = models.JSONField(default=dict, blank=True)
    selected_experience_cover_image_url = models.URLField(blank=True)
    selected_experience_person_count = models.PositiveSmallIntegerField(default=1)

    # Количество человек для подаренной услуги на момент покупки.
    # Нужно как snapshot, чтобы UI/PDF не зависели от текущего выбранного варианта
    # (selected_experience_option может меняться до активации).
    gifted_experience_person_count = models.PositiveSmallIntegerField(default=1)

    # Snapshot полной комбинации (продолжительность + значение раздела) на момент
    # фиксации. `*_person_count` выше — снапшот первой оси; эти поля добавляют
    # остальные. PROTECT на FK бережёт строку опции от удаления, но не её
    # содержимое: переименование формата иначе меняло бы условия уже выпущенного
    # сертификата. Пустой словарь = комбинация не выбрана (и legacy до бэкфилла).
    gifted_experience_variant_snapshot = models.JSONField(default=dict, blank=True)
    selected_experience_variant_snapshot = models.JSONField(default=dict, blank=True)

    # Snapshot цены услуги. Модель — «experience voucher»: цена фиксируется
    # в момент ВЫБОРА услуги (для сертификата = покупка) и держится весь срок
    # действия — рост цены партнёром не должен мешать получить услугу.
    # gifted_experience_price_gel — неизменяемая цена ПОДАРЕННОЙ услуги на момент
    #   покупки (запись о подарке, для инвойса/аудита); не перезаписывается.
    # selected_experience_price_gel — авторитетная «цена, зафиксированная при
    #   выборе» текущей выбранной услуги. На покупке == gifted; при смене услуги
    #   (non-voucher) ре-фиксируется на цену новой услуги; обнуляется на
    #   redeem/no_show. Именно её активация копирует в locked_price_gel.
    gifted_experience_price_gel = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    selected_experience_price_gel = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )

    # Snapshot партнёра (поставщика услуги) на момент покупки — для инвойса,
    # где продавцом выступает партнёр (disclosed-agent). Immutable, чтобы
    # инвойс не менялся при переименовании/отвязке партнёра задним числом.
    partner_name = models.CharField(max_length=200, blank=True)
    partner_legal_name = models.CharField(max_length=255, blank=True)
    partner_tax_id = models.CharField(max_length=64, blank=True)

    recipient_name = models.CharField(max_length=100, blank=True)
    sender_message = models.TextField(blank=True)

    # Данные покупателя и получателя (заполняются при покупке через checkout)
    buyer_email = models.EmailField(blank=True)
    recipient_email = models.EmailField(blank=True)

    # Язык сертификата (для локализации письма и генерации ссылки).
    # По умолчанию — язык приложения на момент покупки.
    locale = models.CharField(
        max_length=2,
        choices=(
            ("ru", "Русский"),
            ("en", "English"),
            ("ka", "ქართული"),
        ),
        default="ru",
        db_index=True,
    )

    # Метки отправки писем (для идемпотентности фоновых задач)
    recipient_email_sent_at = models.DateTimeField(null=True, blank=True)
    buyer_email_sent_at = models.DateTimeField(null=True, blank=True)
    # Метка отправки письма-напоминания о скором истечении срока (pre-expiry).
    pre_expiry_email_sent_at = models.DateTimeField(null=True, blank=True)

    # Аннулирование при возврате средств (Phase 0.3). Ненулевое значение блокирует
    # активацию и даёт сертификату статус "refunded". Проставляется сервисом возврата
    # payments/services/refunds.py.
    refunded_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        # При создании нового сертификата автоматически ставим выбранной услугой ту, которую подарили.
        # Это позволяет сразу активировать без дополнительного шага выбора.
        if self._state.adding and self.selected_experience_id is None and self.gifted_experience_id is not None:
            self.selected_experience_id = self.gifted_experience_id
        # Safety-net: если путь создания не проставил зафиксированную цену выбранной
        # услуги — зеркалим её из цены подарка (selected == gifted при покупке).
        if (
            self._state.adding
            and self.selected_experience_price_gel is None
            and self.gifted_experience_price_gel is not None
        ):
            self.selected_experience_price_gel = self.gifted_experience_price_gel
        if not self.short_code:
            self.short_code = self._generate_unique_short_code()
        super().save(*args, **kwargs)

    @classmethod
    def _generate_unique_short_code(cls, *, max_attempts: int = 10) -> str:
        """Возвращает уникальный короткий номер вида `EX-123456` (6 случайных цифр)."""

        import secrets

        for _ in range(max_attempts):
            number = secrets.randbelow(900_000) + 100_000  # 100000..999999
            candidate = f"EX-{number}"
            if not cls.objects.filter(short_code=candidate).exists():
                return candidate

        raise RuntimeError(
            "Failed to generate a unique certificate short_code after %s attempts" % max_attempts
        )

    def __str__(self) -> str:
        return f"Certificate {self.public_id}"

    @property
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return timezone.now() >= self.expires_at


class NoShowReason(models.Model):
    code = models.SlugField(unique=True)
    title_i18n = models.JSONField(default=dict)
    requires_comment = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "code"]
        verbose_name = "Причина no-show"
        verbose_name_plural = "Причины no-show"

    def __str__(self) -> str:
        return self.code


class CertificateActivation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    certificate = models.ForeignKey(
        Certificate,
        on_delete=models.CASCADE,
        related_name="activations",
    )
    experience = models.ForeignKey(
        Experience,
        on_delete=models.PROTECT,
        related_name="certificate_activations",
    )
    experience_option = models.ForeignKey(
        ExperienceOption,
        on_delete=models.PROTECT,
        related_name="certificate_activations",
        null=True,
        blank=True,
    )

    locked_price_gel = models.DecimalField(max_digits=10, decimal_places=2)

    # Снапшот комбинации на момент активации — пара к locked_price_gel. FK выше
    # защищён PROTECT от удаления, но не от переименования: партнёрский экран
    # активации иначе показал бы текущее название формата, а не проданное, и
    # партнёр оказал бы не то, что купили. Формат — как у Certificate.
    variant_snapshot = models.JSONField(default=dict, blank=True)

    redemption_code = models.CharField(max_length=6, unique=True, editable=False)
    status = models.CharField(
        max_length=20,
        choices=CertificateActivationStatus.choices,
        default=CertificateActivationStatus.ACTIVATED,
    )

    activated_at = models.DateTimeField(auto_now_add=True)
    # Согласованная дата и время проведения услуги (заполняется партнёром при подтверждении).
    booking_date = models.DateTimeField("Дата бронирования", null=True, blank=True)
    booking_confirmed_at = models.DateTimeField(null=True, blank=True)
    booking_confirmed_meta = models.JSONField(default=dict, blank=True)
    # Перенос брони (grace-механизм no-show, Phase 0.4): аудит переносов даты.
    booking_rescheduled_at = models.DateTimeField(null=True, blank=True)
    booking_reschedule_count = models.PositiveSmallIntegerField(default=0)
    booking_rescheduled_meta = models.JSONField(default=dict, blank=True)
    booking_declined_at = models.DateTimeField(null=True, blank=True)
    booking_declined_reason = models.TextField(blank=True)
    booking_declined_meta = models.JSONField(default=dict, blank=True)
    redeemed_at = models.DateTimeField(null=True, blank=True)
    redeemed_meta = models.JSONField(default=dict, blank=True)
    no_show_at = models.DateTimeField(null=True, blank=True)
    no_show_reason = models.ForeignKey(
        NoShowReason,
        on_delete=models.PROTECT,
        related_name="activations",
        null=True,
        blank=True,
    )
    no_show_comment = models.TextField(blank=True)
    no_show_meta = models.JSONField(default=dict, blank=True)

    balance_consumed_at = models.DateTimeField(null=True, blank=True)
    dispute_status = models.CharField(
        max_length=20,
        choices=CertificateActivationDisputeStatus.choices,
        default=CertificateActivationDisputeStatus.OPEN,
    )
    dispute_notes = models.TextField(blank=True)

    partner_payout_status = models.CharField(
        "Выплата партнёру",
        max_length=20,
        choices=PartnerPayoutStatus.choices,
        default=PartnerPayoutStatus.NOT_DUE,
        db_index=True,
    )
    partner_payout_paid_at = models.DateTimeField("Выплачено (дата)", null=True, blank=True)
    partner_payout_reference = models.CharField("Референс/платёж", max_length=120, blank=True)
    partner_payout_notes = models.TextField("Заметки по выплате", blank=True)
    partner_payout_receipt = models.FileField(
        "Квитанция об оплате",
        upload_to=partner_payout_receipt_upload_to,
        blank=True,
    )

    class Meta:
        ordering = ["-activated_at"]

    def __str__(self) -> str:
        return f"Activation {self.id}"

    def save(self, *args, **kwargs):
        if self.status == CertificateActivationStatus.REDEEMED and self.redeemed_at is None:
            self.redeemed_at = timezone.now()
        elif self.status != CertificateActivationStatus.REDEEMED and self.redeemed_at is not None:
            self.redeemed_at = None

        if not self.redemption_code:
            self.redemption_code = self._generate_unique_redemption_code()

        super().save(*args, **kwargs)

    @classmethod
    def _generate_unique_redemption_code(cls) -> str:
        """Генерирует короткий цифровой код для погашения (партнёром).

        Для MVP: 6 цифр, уникальность обеспечиваем проверкой в БД.
        """

        while True:
            code = "".join(str(random.randint(0, 9)) for _ in range(6))
            if not cls.objects.filter(redemption_code=code).exists():
                return code

    @property
    def consumed_statuses(self) -> set[str]:
        return {
            CertificateActivationStatus.REDEEMED,
            CertificateActivationStatus.NO_SHOW,
        }

    @property
    def is_overdue(self) -> bool:
        overdue_days = int(getattr(settings, "PARTNER_ACTIVATION_OVERDUE_DAYS", 7))
        if overdue_days < 1:
            overdue_days = 1
        return (timezone.now() - self.activated_at).days >= overdue_days

    @property
    def overdue_days(self) -> int:
        overdue_after_days = int(getattr(settings, "PARTNER_ACTIVATION_OVERDUE_DAYS", 7))
        if overdue_after_days < 0:
            overdue_after_days = 0
        days_since_activation = (timezone.now() - self.activated_at).days
        return max(days_since_activation - overdue_after_days, 0)

    def get_allowed_actions(self) -> list[str]:
        if self.status == CertificateActivationStatus.ACTIVATED:
            return ["confirm_booking", "decline_booking"]
        if self.status == CertificateActivationStatus.BOOKING_CONFIRMED:
            return ["redeem", "no_show", "reschedule_booking"]
        return []

    def _apply_balance_consumption(self, now):
        if self.status not in self.consumed_statuses or self.balance_consumed_at is not None:
            return

        certificate = Certificate.objects.select_for_update().get(pk=self.certificate_id)
        certificate.balance_gel = max(certificate.balance_gel - self.locked_price_gel, Decimal("0.00"))
        certificate.save(update_fields=["balance_gel", "updated_at"])
        self.balance_consumed_at = now

    def _ensure_partner_payout_due(self):
        if self.balance_consumed_at is None:
            return
        if self.partner_payout_status != PartnerPayoutStatus.NOT_DUE:
            return
        if not Experience.objects.filter(id=self.experience_id, partner__isnull=False).exists():
            return
        self.partner_payout_status = PartnerPayoutStatus.DUE

    def mark_booking_confirmed(self, *, meta: dict[str, Any] | None = None, booking_date=None):
        now = timezone.now()
        if self.status == CertificateActivationStatus.BOOKING_CONFIRMED:
            return
        if self.status != CertificateActivationStatus.ACTIVATED:
            raise ValueError("booking_confirm_invalid_state")

        self.status = CertificateActivationStatus.BOOKING_CONFIRMED
        self.booking_confirmed_at = now
        self.booking_confirmed_meta = meta or {}
        if booking_date is not None:
            self.booking_date = booking_date
        self.save(update_fields=[
            "status",
            "booking_confirmed_at",
            "booking_confirmed_meta",
            "booking_date",
        ])
        self._notify_ops_event("booking_confirmed")

    def mark_booking_declined(self, *, reason: str = "", meta: dict[str, Any] | None = None):
        now = timezone.now()
        if self.status == CertificateActivationStatus.BOOKING_DECLINED:
            return
        if self.status != CertificateActivationStatus.ACTIVATED:
            raise ValueError("booking_decline_invalid_state")

        self.status = CertificateActivationStatus.BOOKING_DECLINED
        self.booking_declined_at = now
        self.booking_declined_reason = reason.strip()
        self.booking_declined_meta = meta or {}
        self.save(update_fields=[
            "status",
            "booking_declined_at",
            "booking_declined_reason",
            "booking_declined_meta",
        ])

    def mark_booking_rescheduled(self, *, booking_date, meta: dict[str, Any] | None = None):
        # Перенос даты брони — «мягкая» альтернатива no-show (grace-механизм): статус
        # остаётся BOOKING_CONFIRMED, баланс не списывается, выплата партнёру не встаёт DUE.
        now = timezone.now()
        if self.status != CertificateActivationStatus.BOOKING_CONFIRMED:
            raise ValueError("reschedule_invalid_state")
        self.booking_date = booking_date
        self.booking_rescheduled_at = now
        self.booking_reschedule_count = (self.booking_reschedule_count or 0) + 1
        self.booking_rescheduled_meta = meta or {}
        self.save(update_fields=[
            "booking_date",
            "booking_rescheduled_at",
            "booking_reschedule_count",
            "booking_rescheduled_meta",
        ])
        self._notify_ops_event("reschedule")

    def mark_redeemed(self, *, meta: dict[str, Any] | None = None):
        now = timezone.now()
        if self.status == CertificateActivationStatus.REDEEMED:
            return
        if self.status not in {
            CertificateActivationStatus.BOOKING_CONFIRMED,
            CertificateActivationStatus.ACTIVATED,
        }:
            raise ValueError("redeem_invalid_state")

        with transaction.atomic():
            activation = CertificateActivation.objects.select_for_update().get(pk=self.pk)
            activation.status = CertificateActivationStatus.REDEEMED
            activation.redeemed_at = now
            activation.redeemed_meta = meta or {}
            activation._apply_balance_consumption(now)
            activation._ensure_partner_payout_due()
            activation.save(update_fields=[
                "status",
                "redeemed_at",
                "redeemed_meta",
                "balance_consumed_at",
                "partner_payout_status",
            ])
            # После погашения сбрасываем выбор услуги: пользователь должен выбрать заново
            Certificate.objects.filter(pk=activation.certificate_id).update(
                selected_experience=None,
                selected_experience_option=None,
                selected_experience_price_gel=None,
            )
            self.refresh_from_db()
            self._notify_ops_event("redeemed")

    def mark_no_show(
        self,
        *,
        reason: NoShowReason,
        comment: str = "",
        meta: dict[str, Any] | None = None,
    ):
        now = timezone.now()
        if self.status == CertificateActivationStatus.NO_SHOW:
            return
        if self.status != CertificateActivationStatus.BOOKING_CONFIRMED:
            raise ValueError("no_show_invalid_state")

        with transaction.atomic():
            activation = CertificateActivation.objects.select_for_update().get(pk=self.pk)
            activation.status = CertificateActivationStatus.NO_SHOW
            activation.no_show_at = now
            activation.no_show_reason = reason
            activation.no_show_comment = comment.strip()
            activation.no_show_meta = meta or {}
            activation._apply_balance_consumption(now)
            activation._ensure_partner_payout_due()
            activation.save(update_fields=[
                "status",
                "no_show_at",
                "no_show_reason",
                "no_show_comment",
                "no_show_meta",
                "balance_consumed_at",
                "partner_payout_status",
            ])
            # После no_show сбрасываем выбор услуги: пользователь должен выбрать заново
            Certificate.objects.filter(pk=activation.certificate_id).update(
                selected_experience=None,
                selected_experience_option=None,
                selected_experience_price_gel=None,
            )
            self.refresh_from_db()
            self._notify_ops_event("no_show")

    def _notify_ops_event(self, event: str) -> None:
        """Ставит операционное уведомление оператору после коммита транзакции.

        on_commit гарантирует, что письмо уйдёт только при реально сохранённой
        смене статуса. Вызывается из mark_* методов; покрывает все пути
        (token-флоу партнёра и legacy-endpoint по коду).
        """

        # Локальный импорт во избежание цикла (tasks импортирует models).
        from certificates.tasks import enqueue_ops_activation_event

        activation_id = str(self.id)
        transaction.on_commit(lambda: enqueue_ops_activation_event(activation_id, event))


class PartnerAccessToken(models.Model):
    activation = models.ForeignKey(
        CertificateActivation,
        on_delete=models.CASCADE,
        related_name="partner_tokens",
    )
    token_hash = models.CharField(max_length=64, unique=True)
    token_salt = models.CharField(max_length=32)

    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    @staticmethod
    def _hash_token(raw_token: str, salt: str) -> str:
        pepper = getattr(settings, "PARTNER_TOKEN_PEPPER", settings.SECRET_KEY)
        payload = f"{pepper}:{salt}:{raw_token}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    @classmethod
    def issue_for_activation(cls, activation: CertificateActivation) -> tuple["PartnerAccessToken", str]:
        raw_token = secrets.token_urlsafe(48)
        token_salt = secrets.token_hex(16)
        token_hash = cls._hash_token(raw_token, token_salt)

        ttl_days = int(getattr(settings, "PARTNER_ACCESS_TOKEN_TTL_DAYS", 60))
        expires_at = None
        if ttl_days > 0:
            expires_at = timezone.now() + timedelta(days=ttl_days)

        token = cls.objects.create(
            activation=activation,
            token_hash=token_hash,
            token_salt=token_salt,
            expires_at=expires_at,
        )
        return token, raw_token

    @classmethod
    def resolve_token(cls, activation: CertificateActivation, raw_token: str) -> "PartnerAccessToken | None":
        candidates = cls.objects.filter(
            activation=activation,
            revoked_at__isnull=True,
        )

        now = timezone.now()
        for candidate in candidates:
            if candidate.expires_at is not None and candidate.expires_at <= now:
                continue
            expected_hash = cls._hash_token(raw_token, candidate.token_salt)
            if constant_time_compare(candidate.token_hash, expected_hash):
                candidate.last_used_at = now
                candidate.save(update_fields=["last_used_at"])
                return candidate

        return None

    @classmethod
    def revoke_active_for_activation(cls, activation: CertificateActivation):
        cls.objects.filter(
            activation=activation,
            revoked_at__isnull=True,
        ).update(revoked_at=timezone.now())


class PartnerActivationEventLog(models.Model):
    activation = models.ForeignKey(
        CertificateActivation,
        on_delete=models.CASCADE,
        related_name="partner_events",
        null=True,
        blank=True,
    )
    action = models.CharField(max_length=64)
    result = models.CharField(max_length=32)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class EmailTemplateKind(models.TextChoices):
    """Вид письма. По одной записи на (kind, locale)."""

    RECIPIENT_CERTIFICATE = "recipient_certificate", "Получателю сертификата"
    BUYER_CERTIFICATE = "buyer_certificate", "Покупателю сертификата"
    PARTNER_AGREEMENT_SIGNED = "partner_agreement_signed", "Партнёру: подписанный договор"
    PRE_EXPIRY_CERTIFICATE = "pre_expiry_certificate", "Получателю: сертификат скоро истекает"


class EmailTemplateLocale(models.TextChoices):
    RU = "ru", "Русский"
    EN = "en", "English"
    KA = "ka", "ქართული"


class EmailTemplate(models.Model):
    """Шаблон email-сообщения, редактируемый через Django admin.

    Одна запись = одно письмо (subject + body) для пары (kind, locale).
    Если записи нет или поле пустое — применяется hardcoded-дефолт из
    `certificates/tasks.py::_EMAIL_DEFAULTS`.

    В теле доступны плейсхолдеры в фигурных скобках `{name}`. Набор
    поддерживаемых плейсхолдеров зависит от `kind`:

    - RECIPIENT_CERTIFICATE:
        {greeting}              — «Здравствуйте, {name}!» или пусто
        {experience_line}       — «Услуга: …\\n» или пусто
        {experience_title}      — название услуги
        {short_code}            — номер сертификата (EX-XXXXXX)
        {amount}                — стоимость услуги в GEL
        {valid_from}            — дата начала действия
        {url}                   — ссылка на сертификат
        {sender_message_block}  — блок «Поздравительный текст: …» или пусто
    - BUYER_CERTIFICATE:
        {short_code}, {valid_from}, {url}
    - PRE_EXPIRY_CERTIFICATE (напоминание о скором истечении):
        {greeting}              — «Здравствуйте, {name}!» или пусто
        {short_code}            — номер сертификата (EX-XXXXXX)
        {experience_title}      — название услуги
        {partner_name}          — название партнёра
        {expires_at}            — дата окончания срока действия
        {url}                   — ссылка на сертификат
        {support_email}         — email поддержки

    Плейсхолдеры, не найденные в контексте, подставляются как пустые
    строки — т.е. опечатка не ломает отправку письма.
    """

    kind = models.CharField(max_length=64, choices=EmailTemplateKind.choices)
    locale = models.CharField(max_length=8, choices=EmailTemplateLocale.choices)
    subject = models.CharField(
        max_length=255,
        help_text="Тема письма. Плейсхолдеры в фигурных скобках тоже работают.",
    )
    body = models.TextField(
        help_text=(
            "Тело письма (plain text, переносы сохраняются). Плейсхолдеры в "
            "фигурных скобках см. в docstring модели или в админских "
            "описаниях вида. Если оставить пустым — используется дефолт из кода."
        ),
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["kind", "locale"],
                name="uniq_email_template_kind_locale",
            ),
        ]
        ordering = ["kind", "locale"]
        verbose_name = "Email template"
        verbose_name_plural = "Email templates"

    def __str__(self) -> str:
        return f"{self.get_kind_display()} [{self.locale}]"

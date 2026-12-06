import uuid

from django.db import models

from catalog.models import Category, City, Experience
from .utils import normalize_title


class SuggestionStatus(models.TextChoices):
    NEW = "new", "New"
    REVIEW = "review", "Review"
    PLANNED = "planned", "Planned"
    ADDED = "added", "Added"
    REJECTED = "rejected", "Rejected"


class SuggestionSource(models.TextChoices):
    USER_SUBMITTED = "user_submitted", "User submitted"
    ADMIN_SEEDED = "admin_seeded", "Admin seeded"


class ContactRequestType(models.TextChoices):
    HELLO = "hello", "General questions"
    SUPPORT = "support", "User support"
    REFUND = "refund", "Refund request"
    PARTNERS = "partners", "Partnership"


class RefundReasonCategory(models.TextChoices):
    DUPLICATE_CHARGE = "duplicate_charge", "Duplicate charge"
    NOT_RECEIVED = "not_received", "Certificate not received"
    SERVICE_UNAVAILABLE = "service_unavailable", "Service unavailable"
    # 14-дневный законный отказ от договора (Закон Грузии о защите прав потребителей).
    STATUTORY_WITHDRAWAL = "statutory_withdrawal", "Statutory withdrawal (14-day)"
    OTHER = "other", "Other"


class Suggestion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    title = models.CharField(max_length=200)
    title_normalized = models.CharField(max_length=200, db_index=True)
    description = models.TextField(blank=True)

    city = models.ForeignKey(
        City,
        on_delete=models.SET_NULL,
        related_name="suggestions",
        null=True,
        blank=True,
        verbose_name="Город",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        related_name="suggestions",
        null=True,
        blank=True,
        verbose_name="Категория",
    )

    experience = models.ForeignKey(
        Experience,
        on_delete=models.SET_NULL,
        related_name="user_suggestions",
        null=True,
        blank=True,
        verbose_name="Впечатление (если добавлено)",
    )

    status = models.CharField(
        max_length=20,
        choices=SuggestionStatus.choices,
        default=SuggestionStatus.NEW,
    )
    source = models.CharField(
        max_length=20,
        choices=SuggestionSource.choices,
        default=SuggestionSource.USER_SUBMITTED,
    )
    is_public = models.BooleanField(default=False)

    # Контактные данные автора (опционально, для связи при обработке)
    submitter_email = models.EmailField("Email автора предложения", max_length=254, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Запрос пользователя"
        verbose_name_plural = "Запросы пользователей"

    def __str__(self) -> str:
        return self.title

    def save(self, *args, **kwargs):
        self.title_normalized = normalize_title(self.title)
        super().save(*args, **kwargs)


class SuggestionVote(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    suggestion = models.ForeignKey(
        Suggestion,
        on_delete=models.CASCADE,
        related_name="votes",
    )
    anon_id = models.CharField(max_length=36)
    ip_hash = models.CharField(max_length=64)
    ua_hash = models.CharField(max_length=64)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["suggestion", "anon_id", "created_at"]),
            models.Index(fields=["ip_hash", "created_at"]),
        ]
        verbose_name = "Голос интереса"
        verbose_name_plural = "Голоса интереса"

    def __str__(self) -> str:
        return f"{self.suggestion_id} {self.anon_id}"


class ContactRequest(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    name = models.CharField("Имя", max_length=120)
    email = models.EmailField("Email", max_length=254)
    request_type = models.CharField(
        "Тип обращения",
        max_length=20,
        choices=ContactRequestType.choices,
    )
    message = models.TextField("Сообщение")
    locale = models.CharField("Локаль", max_length=8, default="ru")

    # Дополнительные поля для запроса возврата (заполняются при request_type=refund)
    certificate_public_id = models.CharField(
        "ID сертификата (public_id)", max_length=64, blank=True
    )
    purchase_email = models.EmailField(
        "Email покупки", max_length=254, blank=True
    )
    purchase_date = models.DateField("Дата покупки", null=True, blank=True)
    purchase_amount_gel = models.DecimalField(
        "Сумма покупки, GEL",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    refund_reason_category = models.CharField(
        "Категория причины возврата",
        max_length=32,
        choices=RefundReasonCategory.choices,
        blank=True,
    )

    # Дополнительные поля для партнёрского обращения (request_type=partners)
    company_name = models.CharField("Название компании", max_length=255, blank=True)
    company_website = models.CharField("Сайт/соцсети", max_length=255, blank=True)
    company_phone = models.CharField("Телефон компании", max_length=32, blank=True)
    company_city = models.CharField("Город", max_length=64, blank=True)
    service_category = models.CharField("Категория услуг", max_length=64, blank=True)

    ip_address = models.GenericIPAddressField("IP адрес", null=True, blank=True)
    user_agent = models.CharField("User-Agent", max_length=512, blank=True)

    is_resolved = models.BooleanField("Решено", default=False, db_index=True)
    resolved_at = models.DateTimeField("Решено (дата)", null=True, blank=True)
    admin_notes = models.TextField("Заметки (админка)", blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Обращение из формы контактов"
        verbose_name_plural = "Обращения из формы контактов"

    def __str__(self) -> str:
        return f"{self.name} <{self.email}>"

    def save(self, *args, **kwargs):
        from django.utils import timezone

        if self.is_resolved and self.resolved_at is None:
            self.resolved_at = timezone.now()
        elif not self.is_resolved and self.resolved_at is not None:
            self.resolved_at = None

        super().save(*args, **kwargs)

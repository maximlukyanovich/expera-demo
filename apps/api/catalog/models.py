import os
import uuid
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from .constants import IMAGE_POSITION_Y_CENTER, IMAGE_POSITION_Y_MAX


def validate_image_size(file):
    """Валидация размера изображения (макс. 5MB)"""
    limit = 5 * 1024 * 1024  # 5MB
    try:
        file_size = file.size
    except Exception:
        return

    if file_size is None:
        return

    if file_size > limit:
        raise ValidationError(f"Файл слишком большой. Максимум: 5MB")


def validate_video_size(file):
    """Валидация размера видео (макс. 50MB)"""
    limit = 50 * 1024 * 1024  # 50MB
    try:
        file_size = file.size
    except Exception:
        return

    if file_size is None:
        return

    if file_size > limit:
        raise ValidationError(f"Файл слишком большой. Максимум: 50MB")


class City(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    slug = models.SlugField(unique=True)
    title = models.CharField("Название", max_length=120)

    # Готовая фраза «где», а не название в именительном: собрать её правилом
    # нельзя. В русском часть городов склоняется («в Мцхете»), а в грузинском
    # предлога нет вовсе — город принимает послеложную форму (ბათუმი → ბათუმში),
    # и для части топонимов правило «отбросить окончание и добавить -ში» не
    # работает. Поэтому форму задаёт оператор, по одной на каждый язык.
    title_locative = models.CharField(
        "Форма «где»",
        max_length=160,
        blank=True,
        help_text=(
            "Город с предлогом, как он читается в заголовке услуги: "
            "«в Батуми», «in Batumi», «ბათუმში». Подставляется в каталоге "
            "и в заголовке вкладки. Если пусто, город не показывается."
        ),
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]
        verbose_name = "Город"
        verbose_name_plural = "Города"

    def __str__(self) -> str:
        return self.title


class ServiceLanguage(models.TextChoices):
    """Языки обслуживания для услуг"""
    RUSSIAN = "ru", "Русский"
    ENGLISH = "en", "English"
    GEORGIAN = "ka", "ქართული"


class Category(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=120)

    description = models.TextField(blank=True)

    image_url = models.URLField("OG изображение (URL)", blank=True)
    icon = models.CharField("Иконка (emoji)", max_length=16, blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self) -> str:
        return self.title


class Subcategory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="subcategories",
        verbose_name="Категория",
    )

    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=120)

    description = models.TextField(blank=True)
    icon = models.CharField("Иконка (emoji)", max_length=16, blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]
        verbose_name = "Подкатегория"
        verbose_name_plural = "Подкатегории"

    def __str__(self) -> str:
        return self.title


def partner_agreement_upload_to(instance, filename):
    """Генерирует путь файла соглашения: partners/agreements/{uuid8}.{ext}"""
    ext = os.path.splitext(filename)[1].lower()
    uid = uuid.uuid4().hex[:8]
    return f"partners/agreements/{uid}{ext}"


class Partner(models.Model):
    """Партнёр/поставщик услуг"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    name = models.CharField("Название", max_length=200)
    legal_name = models.CharField(
        "Юридическое наименование",
        max_length=255,
        blank=True,
        help_text=(
            "Полное юридическое наименование поставщика услуги для инвойса "
            "(напр. «ИП Иванов И. И.»). Если пусто — используется «Название»."
        ),
    )
    tax_id = models.CharField(
        "Идентификационный номер",
        max_length=64,
        blank=True,
        help_text=(
            "Идентификационный номер компании или ИП — как в выписке из реестра "
            "предпринимателей. "
            "Подставляется в договор при выпуске ссылки на подписание. "
            "Можно заполнить позже — поле необязательное."
        ),
    )
    legal_address = models.CharField(
        "Юридический адрес",
        max_length=255,
        blank=True,
        help_text=(
            "Адрес регистрации компании или ИП — как в выписке из реестра. "
            "Показывается Покупателю на чекауте в блоке «Данные продавца» "
            "(преддоговорное раскрытие продавца при агентской модели). "
            "Это НЕ адрес проведения услуги."
        ),
    )
    city = models.ForeignKey(
        City,
        on_delete=models.PROTECT,
        related_name="partners",
        verbose_name="Город",
        null=True,
        blank=True,
        help_text=(
            "Город партнёра. Подставляется как «Город подписания» при выпуске "
            "соглашения — там его ещё можно изменить."
        ),
    )
    email = models.EmailField(
        "Email",
        blank=True,
        help_text=(
            "Внутренний адрес партнёра для писем платформы: уведомления о бронированиях "
            "и копия подписанного договора. Можно оставить пустым — партнёр укажет адрес "
            "сам при подписании соглашения, и он запишется сюда."
        ),
    )
    phone = models.CharField("Телефон", max_length=50, blank=True)
    contact_info = models.TextField(
        "Дополнительные детали",
        blank=True,
        help_text="Дополнительные инструкции и детали для клиента после активации сертификата.",
    )

    is_active = models.BooleanField("Активен", default=True)

    # Системные данные (внутренние)
    account_number = models.CharField("Номер счёта", max_length=100, blank=True)
    commission_rate = models.CharField(
        "Процент комиссии",
        max_length=20,
        default="15",
        help_text='Подставляется в договор как {{ commission_percent }}. Например: "15".',
    )
    agreement_date = models.DateField("Дата заключения соглашения", null=True, blank=True)
    agreement_file = models.FileField(
        "Файл соглашения",
        upload_to=partner_agreement_upload_to,
        blank=True,
    )
    internal_comment = models.TextField("Комментарий", blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Партнёр"
        verbose_name_plural = "Партнёры"

    def __str__(self) -> str:
        return self.name

    @property
    def legal_display_name(self) -> str:
        """Юр-наименование партнёра для показа клиенту: legal_name, иначе обычное name.

        Используется и в инвойсе, и при раскрытии продавца в каталоге — покупатель
        должен видеть одно и то же наименование до оплаты и в документе после неё.
        """
        return (self.legal_name or "").strip() or self.name


class PartnerContact(models.Model):
    """Кастомный контакт партнёра, отображаемый клиенту на странице сертификата.

    Системные `Partner.email` / `Partner.phone` оставлены для внутренней связи
    с партнёром (через них шлются письма платформы), но клиенту они больше
    не показываются. Контактные данные для клиента — этот список: оператор
    сам решает, какие из них публиковать.
    """

    class ContactType(models.TextChoices):
        PHONE = "phone", "Телефон"
        EMAIL = "email", "Email"
        TELEGRAM = "telegram", "Telegram"
        WHATSAPP = "whatsapp", "WhatsApp"
        INSTAGRAM = "instagram", "Instagram"
        OTHER = "other", "Другое"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    partner = models.ForeignKey(
        Partner,
        on_delete=models.CASCADE,
        related_name="contacts",
        verbose_name="Партнёр",
    )
    type = models.CharField(
        "Тип",
        max_length=16,
        choices=ContactType.choices,
        default=ContactType.OTHER,
    )
    label = models.CharField(
        "Подпись",
        max_length=120,
        blank=True,
        help_text=(
            "Опционально. Если пусто — на странице сертификата отобразится "
            "локализованное название типа («Телефон», «Email», «Telegram» и т.д.). "
            "Для типа «Другое» подпись обязательна."
        ),
    )
    value = models.CharField(
        "Значение",
        max_length=255,
        blank=True,
        help_text=(
            "Текст, который видит клиент. Обязателен для phone/email и «Другое». "
            "Для telegram/whatsapp/instagram оставьте пустым — клиент кликнет "
            "по «Подписи»/типу и попадёт по ссылке."
        ),
    )
    link = models.URLField(
        "Ссылка",
        max_length=500,
        blank=True,
        help_text=(
            "Для phone/email формируется автоматически — оставьте пустым. "
            "Для telegram/whatsapp/instagram — обязательна (http:// или https://). "
            "Для «Другое» — опционально."
        ),
    )
    sort_order = models.PositiveIntegerField("Порядок", default=0, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "Контакт партнёра"
        verbose_name_plural = "Контакты партнёра"

    def __str__(self) -> str:
        return f"{self.get_type_display()}: {self.label or self.value}"

    def clean(self) -> None:
        import re

        from django.core.exceptions import ValidationError
        from django.core.validators import EmailValidator

        errors: dict[str, str] = {}
        contact_type = self.type
        value = (self.value or "").strip()
        link = (self.link or "").strip()
        label = (self.label or "").strip()

        if contact_type in (self.ContactType.PHONE, self.ContactType.EMAIL):
            # phone/email: value — то, что мы покажем клиенту, link
            # формируется автоматом (`tel:`/`mailto:`).
            if not value:
                errors["value"] = "Для phone/email значение обязательно."
            if link:
                errors["link"] = (
                    "Для phone/email ссылка формируется автоматически — оставьте пустой."
                )

        elif contact_type in (
            self.ContactType.TELEGRAM,
            self.ContactType.WHATSAPP,
            self.ContactType.INSTAGRAM,
        ):
            # tg/wa/ig: «значение» здесь только мешает (никнейм/телефон/URL
            # выглядят по-разному). Кликабельным становится сам label/тип.
            if value:
                errors["value"] = (
                    f"Для «{self.get_type_display()}» значение не нужно — "
                    "клиент кликнет по подписи и попадёт по ссылке."
                )
            if not link:
                errors["link"] = f"Для «{self.get_type_display()}» ссылка обязательна."

        elif contact_type == self.ContactType.OTHER:
            # other: оператор управляет полным составом. Минимум — label
            # (иначе непонятно, что это за контакт) + либо value, либо link
            # (иначе ничего полезного не показать).
            if not label:
                errors["label"] = "Для типа «Другое» подпись обязательна."
            if not value and not link:
                errors["value"] = (
                    "Для «Другое» укажите значение или ссылку (или то и другое)."
                )

        # Для всех типов с link (кроме phone/email — там link запрещён) —
        # только http(s):// — отсекаем javascript:, data: и опечатки без схемы.
        if link and contact_type not in (self.ContactType.PHONE, self.ContactType.EMAIL):
            if not (link.startswith("http://") or link.startswith("https://")):
                errors["link"] = "Ссылка должна начинаться с http:// или https://."

        # Нормализация phone — оставляем только цифры и ведущий «+», чтобы
        # `tel:` URL на фронте был валидным даже если оператор написал
        # «+995 (555) 123-456».
        if contact_type == self.ContactType.PHONE and value:
            normalized = re.sub(r"[^\d+]", "", value)
            if not normalized:
                errors["value"] = "Телефон должен содержать цифры."

        # Email — формат через стандартный валидатор Django.
        if contact_type == self.ContactType.EMAIL and value:
            try:
                EmailValidator()(value)
            except ValidationError as exc:
                errors["value"] = exc.messages[0] if exc.messages else "Некорректный email."

        if errors:
            raise ValidationError(errors)


class Tag(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    slug = models.SlugField(unique=True)
    title_ru = models.CharField("Название (RU)", max_length=120)
    title_en = models.CharField("Название (EN)", max_length=120)
    title_ka = models.CharField("Название (KA)", max_length=120, blank=True)
    icon = models.CharField("Иконка (emoji)", max_length=16, blank=True)

    is_active = models.BooleanField(default=True)
    sort_order = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "title_ru", "slug"]
        verbose_name = "Тег"
        verbose_name_plural = "Теги"

    def __str__(self) -> str:
        return self.title_ru


def experience_cover_upload_to(instance, filename):
    """Генерирует путь обложки: experiences/covers/{slug}_{uuid8}.{ext}"""
    ext = os.path.splitext(filename)[1].lower()
    uid = uuid.uuid4().hex[:8]
    slug = getattr(instance, 'slug', None) or 'cover'
    return f"experiences/covers/{slug}_{uid}{ext}"


def experience_media_upload_to(instance, filename):
    """Генерирует путь медиафайла: experiences/media/{slug}_{uuid8}.{ext}"""
    ext = os.path.splitext(filename)[1].lower()
    uid = uuid.uuid4().hex[:8]
    experience = getattr(instance, 'experience', None)
    slug = getattr(experience, 'slug', None) or 'media'
    return f"experiences/media/{slug}_{uid}{ext}"


class Experience(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    slug = models.SlugField(
        unique=True,
        help_text=(
            "У новой услуги заполняется сам: английское название плюс город "
            "(когда город выбран). После ручной правки подстановка прекращается. "
            "Слаг участвует в ссылке на услугу — у опубликованной услуги менять "
            "его не стоит: прежние ссылки перестанут открываться."
        ),
    )
    title = models.CharField("Название", max_length=200)
    short_description = models.TextField("Краткое описание", blank=True)
    detailed_description = models.TextField("Подробное описание (как проходит)", blank=True)
    location_description = models.CharField("Описание места проведения", max_length=500, blank=True)
    location_note = models.TextField(
        "Примечание о месте проведения",
        blank=True,
        help_text="Пользовательская сноска в блоке «Место проведения». Если не задана, используется стандартный текст.",
    )

    primary_category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="primary_experiences",
        verbose_name="Основная категория",
        null=True,
        blank=True,
    )

    subcategories = models.ManyToManyField(
        Subcategory,
        related_name="experiences",
        blank=True,
        verbose_name="Подкатегории",
    )

    tags = models.ManyToManyField(
        Tag,
        through="ExperienceTag",
        related_name="experiences",
        blank=True,
        verbose_name="Теги",
    )

    partner = models.ForeignKey(
        Partner,
        on_delete=models.PROTECT,
        related_name="experiences",
        verbose_name="Партнёр",
        null=True,
        blank=True,
    )

    city = models.ForeignKey(
        City,
        on_delete=models.PROTECT,
        related_name="experiences",
        verbose_name="Город",
    )
    meeting_point_address = models.CharField("Место встречи", max_length=255, blank=False)
    meeting_point = models.CharField("Описание места встречи", max_length=200, blank=True)
    activity_area = models.CharField("Место проведения", max_length=200, blank=True)
    meeting_place_is_venue = models.BooleanField(
        "Место встречи = место проведения",
        default=False,
        help_text="Если True, место встречи и место проведения совпадают — поля места проведения в UI скрываются.",
    )
    exact_address = models.CharField(
        "Точный адрес",
        max_length=255,
        blank=True,
        help_text="Точный адрес — отображается только на странице активированного сертификата.",
    )
    meeting_point_lat = models.DecimalField(
        "Координата встречи (широта)",
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    meeting_point_lng = models.DecimalField(
        "Координата встречи (долгота)",
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    # Продолжительность живёт на комбинации (ExperienceOption.duration_minutes) —
    # единственный источник правды. Плоское поле убрано миграциями 0039/0040.

    # Языки обслуживания (список кодов языков: ["ru", "en", "ka"])
    languages = models.JSONField("Языки обслуживания", default=list, blank=True)

    # Доступные месяцы (1..12). Пустой список = доступно круглый год.
    available_months = models.JSONField("Доступные месяцы", default=list, blank=True)

    # Что включено в цену (структура: {"ru": ["...", "..."], "en": [...], "ka": [...]})
    includes_i18n = models.JSONField("Что включено в цену", default=dict, blank=True)

    # Цены и скидки. `price_gel` — денормализованная «цена от»,
    # рассчитывается из минимальной цены активной опции (см. sync_prices_from_options).
    # Default=0 нужен, чтобы Experience можно было создавать в админке до добавления опций
    # (readonly-поле в форме не приходит из POST).
    price_gel = models.DecimalField(
        "Цена (GEL)",
        max_digits=10,
        decimal_places=2,
        default=Decimal("0"),
    )
    discount_percent = models.PositiveSmallIntegerField(
        "Процент скидки",
        null=True,
        blank=True,
        validators=[MaxValueValidator(100)]
    )
    promo_price_gel = models.DecimalField("Промо-цена (GEL)", max_digits=10, decimal_places=2, null=True, blank=True)
    promo_valid_until = models.DateTimeField("Скидка действует до", null=True, blank=True)

    cover_image = models.FileField(
        "Обложка (файл)",
        upload_to=experience_cover_upload_to,
        blank=True,
        validators=[validate_image_size],
    )

    cover_image_url = models.URLField(
        "Обложка (URL)",
        blank=True,
        help_text="Legacy-поле. По умолчанию используйте 'Обложка (файл)'.",
    )

    cover_in_gallery = models.BooleanField(
        "Показывать обложку в галерее",
        default=True,
        help_text=(
            "Обложка идёт первым слайдом галереи, поэтому её не нужно "
            "загружать в медиа второй раз. Снимите галочку, если обложка "
            "нужна только для карточки каталога и сертификата, а в галерее "
            "она лишняя."
        ),
    )

    cover_image_position_y = models.PositiveSmallIntegerField(
        "Выравнивание обложки по вертикали, %",
        default=IMAGE_POSITION_Y_CENTER,
        validators=[MaxValueValidator(IMAGE_POSITION_Y_MAX)],
        help_text=(
            "Какую часть кадра оставлять при обрезке: 0 — верх, 50 — центр, 100 — низ. "
            "Нужно вертикальным фото, у которых по центру оказывается не главное. "
            "Действует в карточке каталога, галерее, чекауте, сертификате и PDF. "
            "Если обложка не задана и подставляется первое фото галереи, берётся "
            "выравнивание того фото."
        ),
    )

    is_active = models.BooleanField("Активен", default=True)
    is_approved = models.BooleanField("Одобрен (модерация)", default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]
        verbose_name = "Впечатление"
        verbose_name_plural = "Впечатления"

    def __str__(self) -> str:
        return self.title

    def sync_prices_from_options(self) -> bool:
        """Денормализует `price_gel` из минимальной цены доступной опции.

        `price_gel` у Experience остаётся в БД для совместимости с существующим
        API/каталогом (единый «ценник от»), но редактируется теперь только
        через `ExperienceOption`. Промо-цена на уровне Experience (`promo_price_gel`)
        устарела — сбрасываем её, если она была задана.

        Возвращает True, если поля изменились и нужно сохранить модель.
        """

        if self.pk is None:
            return False

        available = list(
            self.options.filter(is_available=True).values_list("price_gel", flat=True)
        )
        changed = False

        if available:
            new_price = min(available)
            if self.price_gel != new_price:
                self.price_gel = new_price
                changed = True

        if self.promo_price_gel is not None:
            self.promo_price_gel = None
            changed = True

        return changed

    def clean(self):
        super().clean()

        if self.available_months is None:
            self.available_months = []

        if not isinstance(self.available_months, list):
            raise ValidationError("Доступные месяцы должны быть списком")

        normalized = []
        for value in self.available_months:
            try:
                month = int(value)
            except (TypeError, ValueError) as error:
                raise ValidationError("Месяцы должны быть числами от 1 до 12") from error

            if month < 1 or month > 12:
                raise ValidationError("Месяцы должны быть в диапазоне 1..12")

            if month not in normalized:
                normalized.append(month)

        self.available_months = sorted(normalized)

        if self.cover_image:
            validate_image_size(self.cover_image)

        # Описание места проведения нельзя заполнять без самого места проведения.
        # Ошибку поднимаем как non-field: modeltranslation убирает базовое поле из формы,
        # и привязка к 'location_description' вызывает ValueError в admin.
        loc_desc = (self.location_description or '').strip()
        act_area = (self.activity_area or '').strip()
        if loc_desc and not act_area:
            raise ValidationError('Нельзя заполнить "Описание места проведения" без заполненного "Места проведения".')


class ExperienceTag(models.Model):
    experience = models.ForeignKey(
        Experience,
        on_delete=models.CASCADE,
        related_name="experience_tags",
        verbose_name="Впечатление",
    )
    tag = models.ForeignKey(
        Tag,
        on_delete=models.CASCADE,
        related_name="tag_experiences",
        verbose_name="Тег",
    )

    class Meta:
        db_table = "experience_tags"
        unique_together = [["experience", "tag"]]
        verbose_name = "Связь впечатление-тег"
        verbose_name_plural = "Связи впечатление-тег"

    def __str__(self) -> str:
        return f"{self.experience.title} - {self.tag.slug}"


class PersonCount(models.IntegerChoices):
    """Количество человек для опций услуг"""
    ONE = 1, "1 человек"
    TWO = 2, "2 человека"
    THREE = 3, "3 человека"
    FOUR = 4, "4 человека"
    FIVE_PLUS = 5, "5+ человек"


class OptionGroupKind(models.TextChoices):
    """Вид раздела выбора.

    DURATION зарезервирован: продолжительность живёт отдельной колонкой на комбинации,
    в справочник разделов не заводится. Значение оставлено, чтобы её можно было
    перевести в полноценный раздел без переделки схемы.
    """
    DURATION = "duration", "Продолжительность"
    FORMAT = "format", "Формат"
    CUSTOM = "custom", "Свой раздел"


# Имена query-параметров, занятые чекаутом: слаг раздела с ними совпасть не может.
RESERVED_OPTION_GROUP_SLUGS = frozenset({"experience", "option", "duration"})


class ExperienceOptionGroup(models.Model):
    """Раздел выбора третьего уровня: «Формат» или произвольный раздел партнёра.

    Заголовок переводимый (modeltranslation) и нужен только для CUSTOM: у FORMAT
    подпись берёт фронт из своих i18n-ключей, чтобы не заставлять оператора
    переводить одно и то же слово в каждой услуге.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    experience = models.ForeignKey(
        Experience,
        on_delete=models.CASCADE,
        related_name="option_groups",
        verbose_name="Впечатление",
    )

    kind = models.CharField(
        "Вид раздела",
        max_length=16,
        choices=OptionGroupKind.choices,
        default=OptionGroupKind.FORMAT,
    )

    slug = models.SlugField(
        "Слаг",
        max_length=40,
        help_text="Имя параметра в ссылке на оформление, например format",
    )

    title = models.CharField("Заголовок", max_length=120, blank=True)
    unit = models.CharField(
        "Единица измерения",
        max_length=40,
        blank=True,
        help_text="Необязательный суффикс к значению, например «мин»",
    )

    sort_order = models.IntegerField("Порядок", default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["experience", "slug"],
                name="uniq_experience_option_group_slug",
            ),
        ]
        verbose_name = "Раздел выбора"
        verbose_name_plural = "Разделы выбора"

    def __str__(self) -> str:
        return f"{self.experience.title} - {self.title or self.get_kind_display()}"

    def clean(self):
        super().clean()

        if self.slug in RESERVED_OPTION_GROUP_SLUGS:
            raise ValidationError(
                f"Слаг «{self.slug}» зарезервирован ссылкой на оформление. "
                "Выберите другой."
            )

        # У своего раздела подписи из i18n фронта нет — заголовок обязателен.
        # Проверяем языковые поля напрямую: базовое поле modeltranslation держит
        # синхронным с активным языком, и по нему не видно, заполнены ли остальные.
        if self.kind == OptionGroupKind.CUSTOM:
            missing = [
                code.upper()
                for code in ("ru", "en", "ka")
                if not (getattr(self, f"title_{code}", "") or "").strip()
            ]
            if missing:
                raise ValidationError(
                    "Для своего раздела заголовок нужен на всех языках. "
                    f"Не заполнено: {', '.join(missing)}."
                )


class ExperienceOptionGroupValue(models.Model):
    """Значение раздела выбора: «лепка руками», «гончарный круг», «спортивный массаж»."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    group = models.ForeignKey(
        ExperienceOptionGroup,
        on_delete=models.CASCADE,
        related_name="values",
        verbose_name="Раздел",
    )

    slug = models.SlugField(
        "Слаг",
        max_length=40,
        help_text="Значение параметра в ссылке на оформление, например wheel",
    )

    title = models.CharField("Название", max_length=120)

    sort_order = models.IntegerField("Порядок", default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["group", "slug"],
                name="uniq_experience_option_group_value_slug",
            ),
        ]
        verbose_name = "Значение раздела"
        verbose_name_plural = "Значения раздела"

    def __str__(self) -> str:
        return self.title


class ExperienceOption(models.Model):
    """Комбинация осей выбора с собственной ценой.

    Строка = полный набор координат: количество человек (всегда) плюс, если у услуги
    заданы эти оси, продолжительность и значение раздела третьего уровня. Цена
    абсолютная — надбавки на чипах фронт считает как разницу между комбинациями.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    experience = models.ForeignKey(
        Experience,
        on_delete=models.CASCADE,
        related_name="options",
        verbose_name="Впечатление",
    )

    # Пусто — «по договорённости»: размер группы обсуждается отдельно. Отдельного
    # значения под это заводить не стали: «неопределённое количество» и есть
    # отсутствие числа, а два представления одного состояния разъезжаются — на
    # витрине это дало бы два одинаковых чипа «по договорённости».
    person_count = models.IntegerField(
        "Количество человек",
        choices=PersonCount.choices,
        null=True,
        blank=True,
        help_text="Оставьте пустым, если количество определяется по договорённости.",
    )

    person_count_is_upper_bound = models.BooleanField(
        "До указанного количества",
        default=False,
        help_text=(
            "Комбинация подойдёт и группе поменьше — на витрине «до N чел.». "
            "Без количества значения не имеет."
        ),
    )

    duration_minutes = models.PositiveIntegerField(
        "Продолжительность (минуты)",
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
    )

    group_value = models.ForeignKey(
        ExperienceOptionGroupValue,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="options",
        verbose_name="Значение раздела",
    )

    price_gel = models.DecimalField("Цена (GEL)", max_digits=10, decimal_places=2)

    is_available = models.BooleanField("Доступно", default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Связанную колонку (group_value__sort_order) сюда класть нельзя: она навесила бы
        # LEFT JOIN на каждый запрос к опциям. Порядок значений раздела задаёт Prefetch.
        # nulls_first обязателен: Postgres при ASC ставит NULL в конец, SQLite — в начало.
        ordering = ["person_count", models.F("duration_minutes").asc(nulls_first=True), "created_at"]
        constraints = [
            # Одним ограничением на четыре колонки не обойтись: Postgres считает NULL'ы
            # различными, а UniqueConstraint(nulls_distinct=False) появился только в
            # Django 5.0. Поэтому набор частичных — каждое перечисляет лишь те колонки,
            # ненулевость которых гарантирует его же condition (иначе UniqueConstraint
            # .validate() выходит раньше времени на NULL).
            #
            # Пустое количество («по договорённости») по той же причине требует
            # зеркальной половины: без неё две такие строки прошли бы обе и дали на
            # витрине два неразличимых чипа.
            models.UniqueConstraint(
                fields=["experience", "person_count"],
                condition=models.Q(
                    person_count__isnull=False,
                    duration_minutes__isnull=True,
                    group_value__isnull=True,
                ),
                name="uniq_expopt_person",
            ),
            models.UniqueConstraint(
                fields=["experience", "person_count", "duration_minutes"],
                condition=models.Q(
                    person_count__isnull=False,
                    duration_minutes__isnull=False,
                    group_value__isnull=True,
                ),
                name="uniq_expopt_person_duration",
            ),
            models.UniqueConstraint(
                fields=["experience", "person_count", "group_value"],
                condition=models.Q(
                    person_count__isnull=False,
                    duration_minutes__isnull=True,
                    group_value__isnull=False,
                ),
                name="uniq_expopt_person_group",
            ),
            models.UniqueConstraint(
                fields=["experience", "person_count", "duration_minutes", "group_value"],
                condition=models.Q(
                    person_count__isnull=False,
                    duration_minutes__isnull=False,
                    group_value__isnull=False,
                ),
                name="uniq_expopt_person_duration_group",
            ),
            models.UniqueConstraint(
                fields=["experience"],
                condition=models.Q(
                    person_count__isnull=True,
                    duration_minutes__isnull=True,
                    group_value__isnull=True,
                ),
                name="uniq_expopt_anycount",
            ),
            models.UniqueConstraint(
                fields=["experience", "duration_minutes"],
                condition=models.Q(
                    person_count__isnull=True,
                    duration_minutes__isnull=False,
                    group_value__isnull=True,
                ),
                name="uniq_expopt_anycount_duration",
            ),
            models.UniqueConstraint(
                fields=["experience", "group_value"],
                condition=models.Q(
                    person_count__isnull=True,
                    duration_minutes__isnull=True,
                    group_value__isnull=False,
                ),
                name="uniq_expopt_anycount_group",
            ),
            models.UniqueConstraint(
                fields=["experience", "duration_minutes", "group_value"],
                condition=models.Q(
                    person_count__isnull=True,
                    duration_minutes__isnull=False,
                    group_value__isnull=False,
                ),
                name="uniq_expopt_anycount_duration_group",
            ),
        ]
        verbose_name = "Вариант (комбинация)"
        verbose_name_plural = "Варианты (комбинации)"

    def __str__(self) -> str:
        return f"{self.experience.title} - {self.variant_label()}: {self.price_gel} GEL"

    def variant_label(self) -> str:
        """Человекочитаемая координата комбинации — для админки, логов и __str__.

        Количество может отсутствовать («по договорённости»), и тогда
        `get_person_count_display()` возвращает None — в join такое не отдать.
        """
        if self.person_count is None:
            parts = ["по договорённости"]
        elif self.person_count_is_upper_bound:
            parts = [f"до {self.get_person_count_display()}"]
        else:
            parts = [self.get_person_count_display()]
        if self.duration_minutes:
            parts.append(f"{self.duration_minutes} мин")
        if self.group_value_id:
            parts.append(self.group_value.title)
        return " · ".join(parts)

    def clean(self):
        super().clean()

        # FK сам по себе не мешает прицепить значение раздела чужой услуги.
        if self.group_value_id and self.experience_id:
            if self.group_value.group.experience_id != self.experience_id:
                raise ValidationError(
                    "Значение раздела принадлежит другой услуге."
                )


class MediaType(models.TextChoices):
    PHOTO = "photo", "Фото"
    VIDEO = "video", "Видео"


class ExperienceMedia(models.Model):
    """Медиа-контент для услуги (фото до 10, видео 1)"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    experience = models.ForeignKey(
        Experience,
        on_delete=models.CASCADE,
        related_name="media",
        verbose_name="Впечатление",
    )

    media_type = models.CharField(
        "Тип медиа",
        max_length=10,
        choices=MediaType.choices,
    )

    file = models.FileField(
        "Файл",
        upload_to=experience_media_upload_to,
    )

    order = models.PositiveSmallIntegerField("Порядок", default=0)

    # Alt-текст для изображений (i18n)
    alt_text_i18n = models.JSONField("Alt-текст", default=dict, blank=True)

    image_position_y = models.PositiveSmallIntegerField(
        "Выравнивание по вертикали, %",
        default=IMAGE_POSITION_Y_CENTER,
        validators=[MaxValueValidator(IMAGE_POSITION_Y_MAX)],
        help_text=(
            "0 — верх кадра, 50 — центр, 100 — низ. Для видео не применяется. "
            "Первое фото становится обложкой, если обложка не задана, — тогда "
            "это выравнивание действует и в карточке каталога."
        ),
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "created_at"]
        verbose_name = "Медиа"
        verbose_name_plural = "Медиа"

    def __str__(self) -> str:
        return f"{self.experience.title} - {self.get_media_type_display()} #{self.order}"

    def clean(self):
        """Валидация: лимиты по размеру файла + максимум 10 фото и 1 видео на услугу."""
        super().clean()

        if self.file:
            if self.media_type == MediaType.PHOTO:
                try:
                    validate_image_size(self.file)
                except ValidationError as exc:
                    raise ValidationError({"file": exc.messages})
            elif self.media_type == MediaType.VIDEO:
                try:
                    validate_video_size(self.file)
                except ValidationError as exc:
                    raise ValidationError({"file": exc.messages})

        if self.media_type == MediaType.PHOTO:
            photos_count = ExperienceMedia.objects.filter(
                experience=self.experience,
                media_type=MediaType.PHOTO
            ).exclude(pk=self.pk).count()
            if photos_count >= 10:
                raise ValidationError("Максимум 10 фотографий на услугу")
        elif self.media_type == MediaType.VIDEO:
            videos_count = ExperienceMedia.objects.filter(
                experience=self.experience,
                media_type=MediaType.VIDEO
            ).exclude(pk=self.pk).count()
            if videos_count >= 1:
                raise ValidationError("Максимум 1 видео на услугу")


class Review(models.Model):
    """Отзыв на услугу с рейтингом, комментарием и фото"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    experience = models.ForeignKey(
        Experience,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Впечатление",
    )

    activation = models.OneToOneField(
        "certificates.CertificateActivation",
        on_delete=models.SET_NULL,
        related_name="review",
        null=True,
        blank=True,
        verbose_name="Активация сертификата",
    )

    # Автор отзыва (пока просто имя, позже можно связать с User)
    author_name = models.CharField("Имя автора", max_length=100)
    reviewer_email = models.EmailField("Email автора", max_length=254, blank=True)

    rating = models.PositiveSmallIntegerField(
        "Рейтинг",
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )

    # Комментарий опционален
    comment = models.TextField("Комментарий", blank=True)

    # Фото к отзыву (опционально, одно)
    photo = models.ImageField(
        "Фото",
        upload_to="reviews/%Y/%m/",
        blank=True,
        null=True,
        validators=[validate_image_size],
    )

    # Модерация
    is_approved = models.BooleanField("Одобрен (модерация)", default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"

    def __str__(self) -> str:
        return f"{self.author_name} - {self.experience.title} ({self.rating}/5)"


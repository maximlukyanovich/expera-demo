import json
import logging
from decimal import Decimal, InvalidOperation

from django import forms
from django.contrib import admin, messages
from django.contrib.admin.widgets import AdminFileWidget
from django.core.exceptions import ValidationError
from django.db import models
from django.forms.models import BaseInlineFormSet
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils.html import format_html
from adminsortable2.admin import CustomInlineFormSetMixin, SortableAdminBase, SortableInlineAdminMixin
from modeltranslation.admin import TranslationAdmin, TranslationStackedInline, TranslationTabularInline

from .constants import IMAGE_POSITION_Y_MAX, IMAGE_POSITION_Y_MIN
from .models import (
    Category,
    City,
    Experience,
    ExperienceTag,
    ExperienceMedia,
    ExperienceOption,
    ExperienceOptionGroup,
    ExperienceOptionGroupValue,
    OptionGroupKind,
    Partner,
    PartnerContact,
    PersonCount,
    Review,
    Subcategory,
    Tag,
)


logger = logging.getLogger(__name__)


def make_bool_field_actions(field_name: str, verbose: str):
    """Фабрика admin-actions для массового включения/выключения булева поля.

    Возвращает пару (activate, deactivate). Использует `queryset.update()`,
    поэтому save-сигналы и кастомная логика модели не выполняются — это
    подходит для простых флагов вроде `is_active` / `is_approved`.
    """

    def activate(modeladmin, request, queryset):
        n = queryset.update(**{field_name: True})
        modeladmin.message_user(request, f"Обновлено записей: {n}", messages.SUCCESS)

    activate.short_description = f"Включить «{verbose}» у выбранных"
    activate.__name__ = f"set_{field_name}_true"

    def deactivate(modeladmin, request, queryset):
        n = queryset.update(**{field_name: False})
        modeladmin.message_user(request, f"Обновлено записей: {n}", messages.SUCCESS)

    deactivate.short_description = f"Выключить «{verbose}» у выбранных"
    deactivate.__name__ = f"set_{field_name}_false"

    return activate, deactivate


@admin.register(Category)
class CategoryAdmin(TranslationAdmin):
    list_display = ("title", "icon", "slug", "is_active", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("title", "slug")
    prepopulated_fields = {"slug": ("title",)}
    actions = list(make_bool_field_actions("is_active", "Активен"))


@admin.register(City)
class CityAdmin(TranslationAdmin):
    # Форма «где» в списке — чтобы незаполненный город был виден сразу: без неё
    # каталог просто не покажет город в заголовке, молча и без ошибки.
    list_display = ("title", "slug", "title_locative", "is_active", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("title", "slug")
    prepopulated_fields = {"slug": ("title",)}
    actions = list(make_bool_field_actions("is_active", "Активен"))


@admin.register(Subcategory)
class SubcategoryAdmin(TranslationAdmin):
    list_display = ("title", "icon", "slug", "category", "is_active", "updated_at")
    list_filter = ("is_active", "category")
    search_fields = ("title", "slug")
    prepopulated_fields = {"slug": ("title",)}
    actions = list(make_bool_field_actions("is_active", "Активен"))


class PartnerContactInline(SortableInlineAdminMixin, admin.TabularInline):
    """Кастомные контакты партнёра, отображаемые клиенту на странице сертификата.

    `sort_order` управляется drag-and-drop из adminsortable2 — поле в форме
    не показываем (его автоматически выставляет миксин).
    """
    model = PartnerContact
    extra = 0
    fields = ("type", "label", "value", "link")


@admin.register(Partner)
class PartnerAdmin(SortableAdminBase, TranslationAdmin):
    list_display = (
        "name",
        "city",
        "email",
        "phone",
        "is_active",
        "updated_at",
        "agreement_signed_flag",
        "sign_link_button",
    )
    list_filter = ("is_active", "city")
    list_select_related = ("city",)
    search_fields = ("name", "email")
    actions = list(make_bool_field_actions("is_active", "Активен"))
    inlines = [PartnerContactInline]
    fieldsets = (
        (None, {
            "fields": (
                "name",
                "legal_name",
                "tax_id",
                "city",
                "email",
                "phone",
                "contact_info",
                "is_active",
            ),
        }),
        ("Системные данные", {
            "fields": ("account_number", "commission_rate", "agreement_date", "agreement_file", "internal_comment"),
            "classes": ("collapse",),
        }),
    )

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "<path:object_id>/issue-agreement/",
                self.admin_site.admin_view(self.issue_agreement_view),
                name="catalog_partner_issue_agreement",
            ),
        ]
        return custom + urls

    @admin.display(boolean=True, description="Подписан")
    def agreement_signed_flag(self, obj: Partner) -> bool:
        from agreements.models import AgreementStatus, PartnerAgreement
        return PartnerAgreement.objects.filter(
            partner=obj,
            status=AgreementStatus.SIGNED,
        ).exists()

    @admin.display(description="Договор")
    def sign_link_button(self, obj: Partner):
        from agreements.models import AgreementStatus, PartnerAgreement

        has_draft = PartnerAgreement.objects.filter(
            partner=obj,
            status=AgreementStatus.DRAFT,
        ).exists()
        url = reverse("admin:catalog_partner_issue_agreement", args=[obj.pk])
        text = "Обновить ссылку" if has_draft else "Создать ссылку для подписания"
        return format_html('<a class="button" href="{}">{}</a>', url, text)

    def issue_agreement_view(self, request, object_id):
        """Создаёт или обновляет partner agreement.

        GET — отрисовывает промежуточную форму выбора набора шаблонов
        (`template_name`) для нового соглашения; для уже существующего
        черновика форма пропускается и сразу перевыпускается ссылка.

        POST — создаёт соглашение с выбранным набором или (для черновика)
        обновляет токен.

        - Если у партнёра уже есть неподписанное соглашение → перевыпускаем
          токен (старая ссылка инвалидируется), не плодим дубли.
        - Иначе создаём новое соглашение с prefill из Partner и выбранным
          набором шаблонов.
        """
        from django.template.response import TemplateResponse

        from agreements.admin import build_sign_url
        from agreements.models import (
            AgreementLanguage,
            AgreementStatus,
            AgreementTemplate,
            PartnerAgreement,
        )

        partner = self.get_object(request, object_id)
        if partner is None:
            messages.error(request, "Партнёр не найден.")
            return redirect("admin:catalog_partner_changelist")

        existing_draft = (
            PartnerAgreement.objects
            .filter(partner=partner, status=AgreementStatus.DRAFT)
            .order_by("-created_at")
            .first()
        )

        # Если черновик есть — просто перевыпускаем ссылку, форму выбора шаблона не показываем.
        if existing_draft is not None:
            try:
                raw_token = existing_draft.regenerate_token()
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect("admin:catalog_partner_change", object_id)

            sign_url = build_sign_url(raw_token)
            messages.success(
                request,
                format_html(
                    "Ссылка обновлена. Старая ссылка больше не работает. "
                    "Скопируйте и отправьте партнёру: <code>{0}</code> "
                    '(<a href="{0}" target="_blank" rel="noreferrer">открыть</a>)',
                    sign_url,
                ),
            )
            return redirect("admin:agreements_partneragreement_change", existing_draft.pk)

        # Доступные наборы шаблонов — те, у которых есть активный EN-шаблон
        # (только он юридически обязателен).
        available_template_names = list(
            AgreementTemplate.objects
            .filter(language=AgreementLanguage.EN, is_active=True)
            .order_by("name")
            .values_list("name", flat=True)
        )

        if request.method == "POST":
            template_name = (request.POST.get("template_name") or "default").strip() or "default"
            try:
                agreement, raw_token = PartnerAgreement.issue(
                    partner=partner,
                    # Сторона договора — юридическое наименование (если не заполнено,
                    # берём название). Бренд/название компании партнёра — `Partner.name`.
                    # Имя подписанта партнёр введёт сам на странице подписания, и только
                    # если договор подписывает представитель компании.
                    partner_legal_name=(partner.legal_name or partner.name),
                    partner_tax_id=(partner.tax_id or "").strip(),
                    partner_legal_address=(partner.legal_address or "").strip(),
                    partner_name="",
                    company_name=partner.name,
                    email=partner.email,
                    commission_percent=(partner.commission_rate or "").strip(),
                    template_name=template_name,
                )
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect("admin:catalog_partner_issue_agreement", object_id=object_id)

            sign_url = build_sign_url(raw_token)
            messages.success(
                request,
                format_html(
                    "Ссылка для подписания создана (набор «{0}»). "
                    "Скопируйте и отправьте партнёру: <code>{1}</code> "
                    '(<a href="{1}" target="_blank" rel="noreferrer">открыть</a>)',
                    template_name,
                    sign_url,
                ),
            )
            return redirect("admin:agreements_partneragreement_change", agreement.pk)

        # GET — показываем форму выбора набора шаблонов.
        context = {
            **self.admin_site.each_context(request),
            "title": f"Создать ссылку для подписания — {partner.name}",
            "partner": partner,
            "available_template_names": available_template_names,
            "default_template_name": (
                "default" if "default" in available_template_names
                else (available_template_names[0] if available_template_names else "default")
            ),
            "opts": self.opts,
        }
        return TemplateResponse(
            request,
            "admin/catalog/partner/issue_agreement.html",
            context,
        )


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("title_ru", "icon", "slug", "sort_order", "is_active", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("slug", "title_ru", "title_en", "title_ka")
    ordering = ("sort_order", "title_ru")
    prepopulated_fields = {"slug": ("title_ru",)}
    actions = list(make_bool_field_actions("is_active", "Активен"))


class ExperienceOptionGroupInline(TranslationStackedInline):
    """Разделы выбора третьего уровня.

    Stacked, а не Tabular: два переводимых поля дали бы шесть колонок.
    """
    model = ExperienceOptionGroup
    extra = 0
    fields = ("kind", "slug", "title", "unit", "sort_order")
    prepopulated_fields = {"slug": ("title_en",)}
    verbose_name = "Раздел выбора"
    verbose_name_plural = "Разделы выбора (значения задаются в самом разделе)"


class ExperienceOptionGroupValueInline(TranslationTabularInline):
    model = ExperienceOptionGroupValue
    extra = 1
    fields = ("title", "slug", "sort_order")
    prepopulated_fields = {"slug": ("title_en",)}


@admin.register(ExperienceOptionGroup)
class ExperienceOptionGroupAdmin(TranslationAdmin):
    list_display = ("__str__", "experience", "kind", "slug", "sort_order")
    list_filter = ("kind", "experience")
    search_fields = ("slug", "title_ru", "title_en", "experience__title", "experience__slug")
    ordering = ("experience__title", "sort_order")
    inlines = [ExperienceOptionGroupValueInline]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("experience")


class ExperienceOptionInlineFormSet(BaseInlineFormSet):
    """Проверки, которые частичные UniqueConstraint'ы сделать не могут.

    `Options.total_unique_constraints` отбрасывает всё условное, а инлайн вдобавок
    кладёт родительский FK в `exclude` и зовёт `full_clean(validate_unique=False)`.
    То есть после снятия `unique_together` штатная валидация дублей в админке
    молчит, и оператор получил бы IntegrityError пятисоткой вместо ошибки в форме.
    """

    def clean(self):
        super().clean()

        rows = []
        for form in self.forms:
            if not hasattr(form, "cleaned_data") or not form.cleaned_data:
                continue
            if form.cleaned_data.get("DELETE"):
                continue
            # Раньше здесь отсеивали строки без количества как незаполненные.
            # Пустое количество теперь значит «по договорённости», поэтому
            # ориентируемся на ошибки формы: недозаполненную строку всё равно
            # не сохранить, а валидную — обязаны проверить на дубль.
            if form.errors:
                continue
            rows.append(form)

        if not rows:
            return

        self._check_duplicates(rows)
        self._check_axis_coherence(rows)
        self._check_group_ownership(rows)

    def _check_duplicates(self, rows):
        seen = {}
        for form in rows:
            data = form.cleaned_data
            key = (
                data.get("person_count"),
                data.get("duration_minutes"),
                data.get("group_value").pk if data.get("group_value") else None,
            )
            if key in seen:
                raise ValidationError(
                    "Комбинация повторяется: "
                    f"{self._describe(data)}. Оставьте одну строку на комбинацию."
                )
            seen[key] = form

    def _check_axis_coherence(self, rows):
        """Ось заполнена либо у всех строк, либо ни у одной.

        Полузаполненная ось даёт каскад с дырами: у части вариантов раздел есть,
        у части нет, и выбор упирается в тупик.
        """
        for field, label in (("duration_minutes", "продолжительность"), ("group_value", "раздел")):
            filled = [form for form in rows if form.cleaned_data.get(field)]
            if filled and len(filled) != len(rows):
                empty = [
                    self._describe(form.cleaned_data)
                    for form in rows
                    if not form.cleaned_data.get(field)
                ]
                raise ValidationError(
                    f"Если {label} задан хотя бы у одной комбинации, он нужен у всех. "
                    f"Не заполнено: {'; '.join(empty)}."
                )

    def _check_group_ownership(self, rows):
        for form in rows:
            group_value = form.cleaned_data.get("group_value")
            if group_value and group_value.group.experience_id != self.instance.pk:
                raise ValidationError(
                    f"Значение «{group_value.title}» принадлежит другой услуге."
                )

    @staticmethod
    def _describe(data) -> str:
        person_count = data.get("person_count")
        if person_count is None:
            parts = ["по договорённости"]
        elif data.get("person_count_is_upper_bound"):
            parts = [f"до {person_count} чел."]
        else:
            parts = [f"{person_count} чел."]
        if data.get("duration_minutes"):
            parts.append(f"{data['duration_minutes']} мин")
        if data.get("group_value"):
            parts.append(str(data["group_value"]))
        return " · ".join(parts)


class ExperienceOptionInline(admin.TabularInline):
    model = ExperienceOption
    formset = ExperienceOptionInlineFormSet
    extra = 0
    fields = (
        "person_count",
        "person_count_is_upper_bound",
        "duration_minutes",
        "group_value",
        "price_gel",
        "is_available",
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("group_value__group")

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Ограничивает выбор значениями разделов текущей услуги.

        По умолчанию сюда попали бы значения всех услуг в базе.
        """
        if db_field.name == "group_value":
            object_id = None
            if request is not None and request.resolver_match:
                object_id = request.resolver_match.kwargs.get("object_id")

            if object_id:
                kwargs["queryset"] = (
                    ExperienceOptionGroupValue.objects
                    .filter(group__experience_id=object_id)
                    .select_related("group")
                )
            else:
                # Форма создания: услуги ещё нет, разделов тоже.
                kwargs["queryset"] = ExperienceOptionGroupValue.objects.none()

        return super().formfield_for_foreignkey(db_field, request, **kwargs)


# Пропорции рамок предпросмотра — те места витрины, где картинку реально режет.
# 210:85 у сертификата самое беспощадное, поэтому идёт первым.
COVER_PREVIEW_ASPECTS = (
    {"label": "Сертификат и PDF", "width": 150, "ratio": 85 / 210},
    {"label": "Карточка каталога", "width": 150, "ratio": 10 / 16},
    {"label": "Карточка, десктоп", "width": 130, "ratio": 3 / 4},
    {"label": "Галерея", "width": 150, "ratio": 9 / 16},
)

MEDIA_PREVIEW_ASPECTS = (
    {"label": "Галерея", "width": 112, "ratio": 9 / 16},
    {"label": "Галерея, моб.", "width": 100, "ratio": 3 / 4},
)


class ImagePositionYWidget(forms.NumberInput):
    """Число 0…100 плюс пресеты и живое превью кадрирования.

    Подобрать выравнивание вслепую нельзя: у сертификата кадр 210:85, у карточки
    каталога 16:10, и одна и та же цифра выглядит там по-разному. Виджет рисует
    рамки реальных пропорций и перекраивает их прямо при вводе, до сохранения.

    Селектор пресетов лежит в шаблоне и намеренно не имеет `name`: в POST уходит
    только число. Так один виджет годится и для обычной формы, и для табличного
    инлайна медиа, где отдельное поле формы стоило бы лишней колонки.
    """

    template_name = "catalog/admin/widgets/image_position_y.html"

    class Media:
        js = ("catalog/admin/image-position.js",)
        css = {"all": ("catalog/admin/image-position.css",)}

    def __init__(self, *, source_field: str, aspects, attrs=None):
        super().__init__(attrs={
            "min": IMAGE_POSITION_Y_MIN,
            "max": IMAGE_POSITION_Y_MAX,
            "step": 1,
            **(attrs or {}),
        })
        self.source_field = source_field
        self.aspects = aspects
        # Заполняется формой из instance: сам виджет объекта не видит.
        self.current_url = ""

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        widget = context["widget"]

        widget["image_position"] = {
            "aspects_json": json.dumps(self.aspects, ensure_ascii=False),
            "placeholder": "Выберите файл",
            # Отдаём имя соседнего поля, а не его id. Раньше id собирался здесь
            # заменой хвоста, и в клонированной строке инлайна он оставался с
            # `__prefix__`: Django при клонировании переписывает только `for`,
            # `id` и `name`, а `data-*` не трогает. Скрипт ищет поле по имени
            # внутри своей строки — там индекс не нужен вовсе.
            "source_field": self.source_field,
            # Файла может не быть вовсе: обложка часто задана устаревшим URL-полем,
            # и без этой подсказки превью осталось бы пустым там, где картинка есть.
            "current_url": self.current_url,
        }
        return context


class SafeAdminFileWidget(AdminFileWidget):
    """Безопасный виджет: не падает, если у сохранённого файла нельзя получить URL."""

    def is_initial(self, value):
        if not value:
            return False

        try:
            return bool(getattr(value, "url", None))
        except Exception:
            return False


class SafeExperienceMediaInlineFormSet(CustomInlineFormSetMixin, BaseInlineFormSet):
    """Безопасное удаление inline-медиа: ошибка удаления файла не валит весь POST."""

    def delete_existing(self, obj, commit=True):
        if not commit:
            return

        try:
            obj.delete()
        except Exception:
            logger.exception("Failed to delete ExperienceMedia in admin inline", extra={"media_id": str(obj.pk)})

            queryset = ExperienceMedia._base_manager.filter(pk=obj.pk)
            if queryset.exists():
                queryset._raw_delete(using=queryset.db)


class ExperienceMediaAdminForm(forms.ModelForm):
    """Форма для inline-медиа в админке.

    Важно: загрузка в Cloudinary происходит синхронно при сохранении FileField.
    Если сеть/Cloudinary подвисает, без таймаутов это выглядит как бесконечная загрузка.
    Здесь мы перехватываем исключения и показываем понятную ошибку в форме.
    """

    class Meta:
        model = ExperienceMedia
        fields = "__all__"
        widgets = {
            "image_position_y": ImagePositionYWidget(
                source_field="file",
                aspects=MEDIA_PREVIEW_ASPECTS,
            ),
        }

    def save(self, commit=True):
        try:
            return super().save(commit=commit)
        except (forms.ValidationError, ValidationError):
            raise
        except Exception:
            logger.exception("Failed to save ExperienceMedia in admin (upload may have failed)")
            raise forms.ValidationError(
                "Не удалось загрузить файл медиа. "
                "Проверьте доступ к Cloudinary/интернету на сервере и попробуйте ещё раз."
            )


class ExperienceMediaInline(SortableInlineAdminMixin, admin.TabularInline):
    model = ExperienceMedia
    form = ExperienceMediaAdminForm
    formset = SafeExperienceMediaInlineFormSet
    extra = 1
    fields = ("media_type", "file", "preview", "image_position_y", "alt_text_i18n")
    readonly_fields = ("preview",)
    # Ключ — поле модели, а не формы: `formfield_for_dbfield` ищет по классу
    # колонки. С `forms.FileField` совпадения не было, и виджет молча не
    # применялся — вместе с его защитой от файла, у которого не читается `.url`.
    formfield_overrides = {
        models.FileField: {"widget": SafeAdminFileWidget},
    }

    @admin.display(description="Превью")
    def preview(self, obj):
        if not obj.file:
            return ""

        try:
            file_url = obj.file.url
        except Exception:
            return "Файл недоступен"

        return format_html(
            '<a href="{0}" target="_blank" rel="noreferrer">'
            '<img src="{0}" style="max-height: 80px; max-width: 120px; object-fit: cover;" />'
            '</a>',
            file_url
        )


class ExperienceTagInline(admin.TabularInline):
    model = ExperienceTag
    extra = 1


class LanguagesCheckboxWidget(forms.CheckboxSelectMultiple):
    """Виджет для выбора языков обслуживания"""
    pass


class CitySlugSelect(forms.Select):
    """Селект города, отдающий слаг города в разметку (`data-slug` на `<option>`).

    Нужен скрипту генерации слага впечатления: значение `<option>` — UUID,
    а в слаг должен попасть английский слаг города.
    """

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(
            name, value, label, selected, index, subindex=subindex, attrs=attrs
        )
        city = getattr(value, "instance", None)
        if city is not None:
            option["attrs"]["data-slug"] = city.slug
        return option


class ExperienceAdminForm(forms.ModelForm):
    """Кастомная форма для удобного выбора языков"""

    title_en = forms.CharField(
        label="Название (EN)",
        max_length=200,
        help_text=(
            "Город писать в названии не нужно: в каталоге он добавляется сам — "
            "«Свадебная фотосессия в Батуми». Название на любом языке участвует "
            "в этой склейке одинаково."
        ),
    )
    LANGUAGE_CHOICES = [
        ('ru', 'Русский'),
        ('en', 'English'),
        ('ka', 'ქართული'),
    ]

    MONTH_CHOICES = [
        (1, 'Январь'),
        (2, 'Февраль'),
        (3, 'Март'),
        (4, 'Апрель'),
        (5, 'Май'),
        (6, 'Июнь'),
        (7, 'Июль'),
        (8, 'Август'),
        (9, 'Сентябрь'),
        (10, 'Октябрь'),
        (11, 'Ноябрь'),
        (12, 'Декабрь'),
    ]

    service_languages = forms.MultipleChoiceField(
        choices=LANGUAGE_CHOICES,
        widget=LanguagesCheckboxWidget,
        required=False,
        label="Языки обслуживания",
    )

    available_months = forms.MultipleChoiceField(
        choices=MONTH_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Доступные месяцы",
        help_text="Если ничего не выбрано — услуга доступна круглый год",
    )

    includes_ru = forms.CharField(
        required=False,
        label="Что включено (RU)",
        widget=forms.Textarea(attrs={"rows": 4}),
    )
    includes_en = forms.CharField(
        required=False,
        label="Что включено (EN)",
        widget=forms.Textarea(attrs={"rows": 4}),
    )
    includes_ka = forms.CharField(
        required=False,
        label="Что включено (KA)",
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    # Legacy-поле `cover_image_url` держим только для чтения, чтобы новые обложки
    # заводились файлом. Но без пары «показать и очистить» такая обложка становится
    # несменяемой: файла у неё нет, поэтому штатного чекбокса «Очистить» от
    # FileField в форме тоже нет. Отдельная галочка закрывает эту дыру, не открывая
    # поле на ввод. В fieldset попадает только когда чистить действительно есть что
    # (см. `ExperienceAdmin.get_fieldsets`).
    clear_cover_image_url = forms.BooleanField(
        required=False,
        label="Очистить обложку (URL)",
        help_text="Уберёт устаревшую обложку-ссылку при сохранении. Файл-обложку не трогает.",
    )

    class Meta:
        model = Experience
        fields = '__all__'
        widgets = {
            "cover_image_position_y": ImagePositionYWidget(
                source_field="cover_image",
                aspects=COVER_PREVIEW_ASPECTS,
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            # Загружаем сохранённые языки из JSONField
            self.initial['service_languages'] = self.instance.languages or []
            self.initial['available_months'] = [
                str(month)
                for month in (self.instance.available_months or [])
            ]
            # Только устаревшая обложка-ссылка: у неё нет файла, и без подсказки
            # превью осталось бы пустым. Фолбэк на первое фото галереи сюда больше
            # не подставляем — он считался один раз при отрисовке страницы и потом
            # не менялся, показывая прошлую картинку. Этот фолбэк живёт на клиенте,
            # где видит несохранённые изменения в галерее.
            position_widget = self.fields["cover_image_position_y"].widget
            if isinstance(position_widget, ImagePositionYWidget):
                position_widget.current_url = (self.instance.cover_image_url or "").strip()

            includes_i18n = self.instance.includes_i18n or {}
            for language in ('ru', 'en', 'ka'):
                raw_value = includes_i18n.get(language, [])
                if isinstance(raw_value, list):
                    value = '\n'.join([str(item).strip() for item in raw_value if str(item).strip()])
                elif isinstance(raw_value, str):
                    value = raw_value.strip()
                else:
                    value = ''
                self.initial[f'includes_{language}'] = value

    def save(self, commit=True):
        # Сохраняем выбранные языки в JSONField
        instance = super().save(commit=False)
        instance.languages = self.cleaned_data.get('service_languages', [])
        instance.available_months = sorted([
            int(month)
            for month in self.cleaned_data.get('available_months', [])
        ])
        includes_i18n = {}
        for language in ('ru', 'en', 'ka'):
            raw_text = (self.cleaned_data.get(f'includes_{language}') or '').strip()
            includes_i18n[language] = [
                line.strip()
                for line in raw_text.split('\n')
                if line.strip()
            ]
        instance.includes_i18n = includes_i18n
        if self.cleaned_data.get('clear_cover_image_url'):
            instance.cover_image_url = ''
        if commit:
            instance.save()
            self.save_m2m()
        return instance


@admin.register(Experience)
class ExperienceAdmin(SortableAdminBase, TranslationAdmin):
    form = ExperienceAdminForm
    list_display = ("title", "partner", "city", "price_gel", "is_active", "is_approved", "updated_at")
    list_filter = ("city", "is_active", "is_approved", "primary_category", "partner")
    search_fields = ("title", "slug")
    actions = [
        *make_bool_field_actions("is_active", "Активен"),
        *make_bool_field_actions("is_approved", "Одобрен"),
    ]

    class Media:
        # Слаг собирается из названия (EN) и слага города, поэтому вместо
        # `prepopulated_fields` — свой скрипт: штатный механизм Django читает
        # `value` полей-источников, а у селекта города это UUID.
        # `urlify.js` подключаем сами — без `prepopulated_fields` админка его
        # больше не отдаёт.
        #
        # `experience-cover-source.js` связывает превью обложки с галереей: когда
        # обложка не задана, на витрину уходит первое фото, и превью должно
        # показывать именно его. Скрипт опирается на API, которое выставляет
        # `image-position.js` — тот приезжает раньше, вместе с виджетом поля.
        js = (
            "admin/js/urlify.js",
            "catalog/admin/experience-slug.js",
            "catalog/admin/experience-cover-source.js",
        )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "city":
            kwargs["widget"] = CitySlugSelect
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def get_fieldsets(self, request, obj=None):
        """Прячет галочку очистки legacy-обложки, когда очищать нечего.

        У новой услуги и у услуги с обложкой-файлом устаревшее поле пустое, и
        галочка была бы просто шумом в форме.
        """
        fieldsets = super().get_fieldsets(request, obj)
        if obj is not None and (obj.cover_image_url or "").strip():
            return fieldsets

        return tuple(
            (
                name,
                {
                    **options,
                    "fields": tuple(
                        field for field in options.get("fields", ())
                        if field != "clear_cover_image_url"
                    ),
                },
            )
            for name, options in fieldsets
        )

    readonly_fields = (
        "cover_image_preview",
        "cover_image_url",
        "price_gel",
        "promo_price_gel",
        "generate_combinations_button",
    )

    formfield_overrides = {
        models.FileField: {"widget": SafeAdminFileWidget},
    }

    filter_horizontal = ("subcategories",)

    inlines = [
        ExperienceOptionGroupInline,
        ExperienceOptionInline,
        ExperienceMediaInline,
        ExperienceTagInline,
    ]

    def get_queryset(self, request):
        return (
            super().get_queryset(request)
            .prefetch_related("options__group_value__group", "option_groups__values")
        )

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "<path:object_id>/generate-combinations/",
                self.admin_site.admin_view(self.generate_combinations_view),
                name="catalog_experience_generate_combinations",
            ),
        ]
        return custom + urls

    fieldsets = (
        ("Основная информация", {
            "fields": ("slug", "title", "short_description", "detailed_description", "partner")
        }),
        ("Локация", {
            "fields": (
                "city",
                "meeting_place_is_venue",
                "meeting_point_address",
                "meeting_point",
                "activity_area",
                "location_description",
                "location_note",
                "meeting_point_lat",
                "meeting_point_lng",
                "exact_address",
            )
        }),
        ("Параметры", {
            "fields": (
                "primary_category",
                "subcategories",
                "service_languages",
                "available_months",
                "includes_ru",
                "includes_en",
                "includes_ka",
            )
        }),
        ("Цены (автоматически)", {
            "classes": ("collapse",),
            "description": (
                "Цены и продолжительность задаются в блоке «Варианты (комбинации)» ниже: "
                "одна строка — одна комбинация количества человек, продолжительности и "
                "значения раздела. Поле «Цена» здесь — денормализованное «от», "
                "обновляется автоматически."
            ),
            "fields": ("price_gel", "promo_price_gel", "generate_combinations_button"),
        }),
        ("Акция", {
            "description": (
                "Процент скидки и срок применяются ко всем опциям автоматически. "
                "Для отмены акции очистите «Скидка действует до»."
            ),
            "fields": ("discount_percent", "promo_valid_until"),
        }),
        ("Медиа", {
            "description": (
                "Обложку задаёт файл. «Обложка (URL)» — устаревшее поле: оно ещё "
                "работает, но применяется, только когда файл не загружен."
            ),
            "fields": (
                "cover_image",
                "cover_image_preview",
                "cover_image_position_y",
                "cover_in_gallery",
                "cover_image_url",
                "clear_cover_image_url",
            ),
        }),
        ("Статус", {
            "fields": ("is_active", "is_approved")
        }),
    )

    @admin.display(description="Превью обложки")
    def cover_image_preview(self, obj: Experience):
        if not obj.cover_image:
            return ""

        try:
            file_url = obj.cover_image.url
        except Exception:
            return "Файл недоступен"

        return format_html(
            '<a href="{0}" target="_blank" rel="noreferrer">'
            '<img src="{0}" style="max-height: 100px; max-width: 140px; object-fit: cover;" />'
            '</a>',
            file_url
        )

    @admin.display(description="Заполнение комбинаций")
    def generate_combinations_button(self, obj: Experience):
        if not obj or not obj.pk:
            return "Доступно после первого сохранения услуги."

        url = reverse("admin:catalog_experience_generate_combinations", args=[obj.pk])
        return format_html(
            '<a class="button" href="{}">Сгенерировать комбинации</a>',
            url,
        )

    def generate_combinations_view(self, request, object_id):
        """Достраивает недостающие комбинации по декартову произведению осей.

        Пять количеств × две продолжительности × два формата — это двадцать строк
        руками. Кнопка создаёт только отсутствующие, ничего не удаляет и не трогает
        уже проставленные цены. Новые строки помечаются недоступными, чтобы
        комбинация без цены не попала в каталог.
        """
        from django.template.response import TemplateResponse

        experience = self.get_object(request, object_id)
        if experience is None:
            messages.error(request, "Услуга не найдена.")
            return redirect("admin:catalog_experience_changelist")

        group_values = list(
            ExperienceOptionGroupValue.objects
            .filter(group__experience_id=experience.pk)
            .select_related("group")
            .order_by("group__sort_order", "sort_order")
        )

        if request.method == "POST":
            person_counts = [int(value) for value in request.POST.getlist("person_counts")]
            durations = _parse_durations(request.POST.get("durations", ""))
            value_ids = set(request.POST.getlist("group_values"))
            selected_values = [value for value in group_values if str(value.pk) in value_ids]
            base_price = (request.POST.get("base_price") or "0").replace(",", ".").strip()

            if not person_counts:
                messages.error(request, "Выберите хотя бы одно количество человек.")
                return redirect("admin:catalog_experience_generate_combinations", object_id=object_id)

            try:
                price = Decimal(base_price)
            except InvalidOperation:
                messages.error(request, f"Не удалось разобрать цену «{base_price}».")
                return redirect("admin:catalog_experience_generate_combinations", object_id=object_id)

            created = _create_missing_combinations(
                experience=experience,
                person_counts=person_counts,
                durations=durations or [None],
                values=selected_values or [None],
                price=price,
            )

            if created:
                messages.success(
                    request,
                    f"Создано комбинаций: {created}. Проставьте цены и включите доступность.",
                )
            else:
                messages.info(request, "Новых комбинаций нет — все уже заведены.")

            return redirect("admin:catalog_experience_change", object_id)

        existing_durations = sorted({
            option.duration_minutes
            for option in experience.options.all()
            if option.duration_minutes
        })

        context = {
            **self.admin_site.each_context(request),
            "title": f"Сгенерировать комбинации — {experience.title}",
            "experience": experience,
            "person_count_choices": PersonCount.choices,
            "group_values": group_values,
            "durations_prefill": ", ".join(str(value) for value in existing_durations),
            "opts": self.opts,
        }
        return TemplateResponse(
            request,
            "admin/catalog/experience/generate_combinations.html",
            context,
        )


def _parse_durations(raw: str) -> list[int]:
    """Разбирает «120, 180» в [120, 180]; мусор молча отбрасывает."""
    durations = []
    for chunk in raw.replace(";", ",").split(","):
        chunk = chunk.strip()
        if not chunk.isdigit():
            continue
        value = int(chunk)
        if value > 0 and value not in durations:
            durations.append(value)
    return durations


def _create_missing_combinations(*, experience, person_counts, durations, values, price) -> int:
    """Создаёт отсутствующие комбинации. Возвращает количество созданных."""
    existing = {
        (option.person_count, option.duration_minutes, option.group_value_id)
        for option in experience.options.all()
    }

    to_create = []
    for person_count in person_counts:
        for duration in durations:
            for value in values:
                key = (person_count, duration, value.pk if value else None)
                if key in existing:
                    continue
                existing.add(key)
                to_create.append(
                    ExperienceOption(
                        experience=experience,
                        person_count=person_count,
                        duration_minutes=duration,
                        group_value=value,
                        price_gel=price,
                        is_available=False,
                    )
                )

    ExperienceOption.objects.bulk_create(to_create)
    return len(to_create)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("author_name", "experience", "activation", "rating", "is_approved", "created_at")
    list_filter = ("rating", "is_approved", "created_at")
    search_fields = ("author_name", "comment", "experience__title")
    readonly_fields = ("created_at", "updated_at", "photo_preview")
    actions = list(make_bool_field_actions("is_approved", "Одобрен"))

    fieldsets = (
        ("Отзыв", {
            "fields": ("experience", "activation", "author_name", "rating", "comment", "photo", "photo_preview")
        }),
        ("Модерация", {
            "fields": ("is_approved", "created_at", "updated_at")
        }),
    )

    @admin.display(description="Превью")
    def photo_preview(self, obj):
        if not obj.photo:
            return ""

        try:
            photo_url = obj.photo.url
        except Exception:
            return "Файл недоступен"

        return format_html(
            '<a href="{0}" target="_blank" rel="noreferrer">'
            '<img src="{0}" style="max-height: 100px; max-width: 140px; object-fit: cover;" />'
            '</a>',
            photo_url
        )


@admin.register(ExperienceTag)
class ExperienceTagAdmin(admin.ModelAdmin):
    list_display = ("experience", "tag")
    search_fields = ("experience__title", "tag__slug", "tag__title_ru")


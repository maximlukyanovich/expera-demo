"""Django admin для партнёрских соглашений."""
from __future__ import annotations

from django.conf import settings
from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils.html import format_html
from modeltranslation.admin import TranslationAdmin

from .models import (
    AgreementEventLog,
    AgreementStatus,
    AgreementTemplate,
    OperatorProfile,
    PartnerAgreement,
)


def build_sign_url(raw_token: str) -> str:
    """Возвращает абсолютный URL страницы подписания на английской локали.

    Договор юридически оформляется на EN — поэтому и ссылка по умолчанию
    ведёт на /en (партнёр всё равно сможет переключить язык просмотра в
    интерфейсе на RU/KA для ознакомления).
    """
    base = getattr(settings, "PUBLIC_WEB_BASE_URL", "http://localhost:3000").rstrip("/")
    return f"{base}/en/partner/sign/{raw_token}"


@admin.register(OperatorProfile)
class OperatorProfileAdmin(TranslationAdmin):
    list_display = ("platform_name", "legal_name", "email", "phone", "has_signature", "updated_at")
    fieldsets = (
        ("Платформа / оператор", {
            "description": (
                "Единственный источник реквизитов для документов: партнёрского договора, "
                "инвойса и писем. Имя и адрес заполняются на трёх языках — договор "
                "рендерится во всех трёх, инвойс берёт локаль покупателя. "
                "Организационно-правовая форма («ИП» / «Individual Entrepreneur») "
                "проставляется самим документом, здесь нужно только ФИО."
            ),
            "fields": (
                "platform_name",
                "legal_name",
                "tax_id",
                "personal_id",
                "address",
                "email",
                "phone",
                "signature",
                "signature_preview",
            ),
        }),
        ("Срок действия договора и уведомление о расторжении", {
            "description": (
                "Указываются числами. В шаблон договора подставляются как "
                "{{ term_label }} и {{ notice_period_label }} с автоматическим "
                "форматированием по языку шаблона: 12 мес. → «1 год / 1 year / 1 წელი», "
                "30 дней → «30 дней / 30 days / 30 დღე». "
                "Сам текст пунктов договора редактируется в разделе «Шаблоны договоров»."
            ),
            "fields": ("agreement_term_months", "agreement_notice_period_days"),
        }),
    )
    readonly_fields = ("signature_preview",)

    def has_add_permission(self, request):
        # Singleton — только одна запись.
        return not OperatorProfile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(boolean=True, description="Подпись загружена")
    def has_signature(self, obj: OperatorProfile) -> bool:
        return bool(obj.signature)

    @admin.display(description="Превью подписи")
    def signature_preview(self, obj: OperatorProfile):
        if not obj or not obj.signature:
            return "—"
        try:
            url = obj.signature.url
        except Exception:
            return "Файл недоступен"
        return format_html(
            '<img src="{}" style="max-height: 80px; max-width: 240px; '
            'background: #fff; padding: 4px; border: 1px solid #ddd;" />',
            url,
        )


@admin.register(AgreementTemplate)
class AgreementTemplateAdmin(admin.ModelAdmin):
    list_display = ("name", "label", "language", "version", "is_active", "updated_at")
    list_filter = ("name", "language", "is_active")
    search_fields = ("name", "label")
    actions = ["duplicate_templates"]
    fieldsets = (
        (None, {
            "description": (
                "Тело договора в Markdown. Доступные плейсхолдеры (можно использовать в любом месте): "
                "<code>{{ partner_legal_name }}</code>, <code>{{ partner_tax_id }}</code>, "
                "<code>{{ partner_name }}</code>, <code>{{ company_name }}</code>, "
                "<code>{{ commission_percent }}</code>, <code>{{ date }}</code>, "
                "<code>{{ operator_legal_name }}</code>, <code>{{ platform_name }}</code>, "
                "<code>{{ operator_email }}</code>, <code>{{ operator_phone }}</code>, "
                "<code>{{ operator_tax_id }}</code>, "
                "<code>{{ term_label }}</code>, <code>{{ notice_period_label }}</code>, "
                "<code>{{ city }}</code>, <code>{{ partner_position }}</code>. "
                "<br/>Для условного блока используйте <code>{% if company_name %}…{% endif %}</code>. "
                "<br/>Срок и срок уведомления редактируются в «Профиле оператора». "
                "<br/>«Имя набора» (<code>name</code>) группирует шаблоны: например, набор "
                "<code>default</code> используется по умолчанию, а отдельный набор "
                "(<code>partner-x</code>) можно завести для партнёра с особыми условиями. "
                "На каждую пару (имя набора, язык) допустим только один активный шаблон. "
                "<br/>При создании нового шаблона его текст автоматически "
                "копируется из активного шаблона того же набора и языка (если есть), "
                "иначе — из набора «default» того же языка, иначе — из английского."
            ),
            "fields": ("name", "label", "language", "version", "is_active", "content", "created_at", "updated_at"),
        }),
    )
    readonly_fields = ("created_at", "updated_at")
    ordering = ("name", "language", "-version")

    def get_changeform_initial_data(self, request):
        """Префил `content` из существующего шаблона при создании нового.

        Источник по приоритету:
          1. Активный шаблон того же набора и языка.
          2. Активный шаблон набора «default» того же языка.
          3. Активный английский шаблон того же набора.
          4. Активный английский шаблон набора «default».
          5. Любой шаблон того же набора с максимальной версией.
        Также автоматически предлагается next-version + 1.
        """
        initial = super().get_changeform_initial_data(request)
        language = (initial.get("language") or request.GET.get("language") or "en").lower()
        if language not in {"en", "ru", "ka"}:
            language = "en"

        name = (initial.get("name") or request.GET.get("name") or "default").strip() or "default"

        source = (
            AgreementTemplate.objects.filter(name=name, language=language, is_active=True).first()
            or AgreementTemplate.objects.filter(name="default", language=language, is_active=True).first()
            or AgreementTemplate.objects.filter(name=name, language="en", is_active=True).first()
            or AgreementTemplate.objects.filter(name="default", language="en", is_active=True).first()
            or AgreementTemplate.objects.filter(name=name, language=language).order_by("-version").first()
            or AgreementTemplate.objects.order_by("name", "language", "-version").first()
        )
        if source and not initial.get("content"):
            initial["content"] = source.content
        if not initial.get("language"):
            initial["language"] = language
        if not initial.get("name"):
            initial["name"] = name

        max_version = (
            AgreementTemplate.objects.filter(name=name, language=language)
            .order_by("-version")
            .values_list("version", flat=True)
            .first()
        )
        if max_version and not initial.get("version"):
            initial["version"] = max_version + 1
        return initial

    @admin.action(description="Дублировать как новую версию (неактивную)")
    def duplicate_templates(self, request, queryset):
        created = 0
        for source in queryset:
            max_version = (
                AgreementTemplate.objects
                .filter(name=source.name, language=source.language)
                .order_by("-version")
                .values_list("version", flat=True)
                .first()
            ) or 0
            AgreementTemplate.objects.create(
                name=source.name,
                label=source.label,
                language=source.language,
                version=max_version + 1,
                content=source.content,
                is_active=False,
            )
            created += 1
        self.message_user(
            request,
            f"Создано копий: {created}. Все — неактивные. Активируйте нужные после редактирования.",
            level=messages.SUCCESS,
        )


@admin.register(PartnerAgreement)
class PartnerAgreementAdmin(admin.ModelAdmin):
    list_display = (
        "__str__",
        "partner",
        "template_name",
        "status_label",
        "signed_at",
        "expires_at",
        "created_at",
    )
    list_filter = ("status", "template_name")
    search_fields = (
        "partner_legal_name",
        "partner_tax_id",
        "partner_name",
        "company_name",
        "email",
        "signed_partner_legal_name",
        "signed_partner_name",
        "signed_email",
    )
    readonly_fields = (
        "id",
        "template_name",
        "sign_url_display",
        "regenerate_token_button",
        "token",
        "expires_at",
        "signed_partner_legal_name",
        "signed_partner_tax_id",
        "signed_partner_name",
        "signed_company_name",
        "signed_partner_position",
        "signed_email",
        "signed_at",
        "signed_ip",
        "signed_user_agent",
        "snapshot_content",
        "signed_pdf",
        "signature_preview",
        "created_at",
        "updated_at",
    )
    fieldsets = (
        ("Общее", {
            "fields": (
                "id",
                "partner",
                "status",
                "sign_url_display",
                "regenerate_token_button",
                "expires_at",
                "created_at",
                "updated_at",
            ),
        }),
        ("Шаблон", {
            "fields": ("template_name", "template_en", "template_ru", "template_ka"),
        }),
        ("Prefill", {
            "description": (
                "Условия для конкретного партнёра. При создании копируются из «Профиля оператора», "
                "но могут быть отредактированы здесь до подписания."
            ),
            "fields": (
                "partner_legal_name",
                "company_name",
                "partner_tax_id",
                "partner_name",
                "partner_position",
                "email",
                "commission_percent",
                "term_months",
                "notice_period_days",
                "city",
            ),
        }),
        ("Подпись (после signing)", {
            "classes": ("collapse",),
            "fields": (
                "signed_partner_legal_name",
                "signed_company_name",
                "signed_partner_tax_id",
                "signed_partner_name",
                "signed_partner_position",
                "signed_email",
                "signed_at",
                "signed_ip",
                "signed_user_agent",
                "signature_preview",
                "signed_pdf",
                "snapshot_content",
            ),
        }),
        ("Token (raw)", {
            "classes": ("collapse",),
            "fields": ("token",),
        }),
    )

    def has_add_permission(self, request):
        # Создавать соглашения можно только через кнопку «Создать ссылку для подписания»
        # на странице партнёра (catalog.PartnerAdmin) — иначе токен не сгенерируется.
        return False

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "<path:object_id>/regenerate-token/",
                self.admin_site.admin_view(self.regenerate_token_view),
                name="agreements_partneragreement_regenerate_token",
            ),
        ]
        return custom + urls

    def regenerate_token_view(self, request, object_id):
        agreement = self.get_object(request, object_id)
        if agreement is None:
            messages.error(request, "Соглашение не найдено.")
            return redirect("admin:agreements_partneragreement_changelist")

        try:
            raw_token = agreement.regenerate_token()
        except ValueError as exc:
            messages.error(request, str(exc))
            return redirect("admin:agreements_partneragreement_change", object_id)

        sign_url = build_sign_url(raw_token)
        messages.success(
            request,
            format_html(
                "Новая ссылка для подписания: <code>{0}</code> "
                '(<a href="{0}" target="_blank" rel="noreferrer">открыть</a>). '
                "Старая ссылка больше не работает.",
                sign_url,
            ),
        )
        return redirect("admin:agreements_partneragreement_change", object_id)

    @admin.display(description="Статус", ordering="status")
    def status_label(self, obj: PartnerAgreement) -> str:
        return obj.get_status_display()

    @admin.display(description="Ссылка для подписания")
    def sign_url_display(self, obj: PartnerAgreement):
        if not obj or not obj.pk or not obj.token:
            return "—"
        if obj.is_expired and not obj.is_signed:
            return "Срок действия токена истёк. Нажмите «Перевыпустить ссылку»."
        full_url = build_sign_url(obj.token)
        relative = obj.sign_url_path
        # После подписания ссылка остаётся валидной: страница показывает
        # signed-state с PDF. Это удобно — оператор может переслать её
        # партнёру, чтобы тот скачал подписанный PDF без логина в админку.
        # Поэтому ссылку показываем всегда, но с подсказкой про статус.
        note = (
            "Договор подписан — по ссылке открывается signed-state с PDF."
            if obj.is_signed
            else "Скопируйте и отправьте партнёру."
        )
        return format_html(
            '<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">'
            '<a href="{0}" target="_blank" rel="noreferrer" '
            'style="font-family:monospace;word-break:break-all;">{0}</a>'
            '</div>'
            '<div style="color:#888;font-size:11px;margin-top:4px;">'
            '{2}<br/>Относительный путь: <code style="font-size:11px;">{1}</code>'
            '</div>',
            full_url,
            relative,
            note,
        )

    @admin.display(description="Перевыпустить ссылку")
    def regenerate_token_button(self, obj: PartnerAgreement):
        if not obj or not obj.pk:
            return "—"
        if obj.is_signed:
            return "Договор уже подписан — перевыпуск невозможен."
        url = reverse("admin:agreements_partneragreement_regenerate_token", args=[obj.pk])
        return format_html(
            '<a class="button" href="{}">Перевыпустить ссылку</a> '
            '<span style="color:#888;font-size:11px;">'
            'Старая ссылка перестанет работать.</span>',
            url,
        )

    @admin.display(description="Превью подписи партнёра")
    def signature_preview(self, obj: PartnerAgreement):
        if not obj or not obj.signature_image:
            return "—"
        try:
            url = obj.signature_image.url
        except Exception:
            return "Файл недоступен"
        return format_html(
            '<img src="{}" style="max-height: 80px; background: #fff; '
            'padding: 4px; border: 1px solid #ddd;" />',
            url,
        )


@admin.register(AgreementEventLog)
class AgreementEventLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "agreement", "action", "result", "ip")
    list_filter = ("action", "result")
    search_fields = ("agreement__partner_name", "ip")
    readonly_fields = (
        "agreement",
        "action",
        "result",
        "ip",
        "user_agent",
        "details",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

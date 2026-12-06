from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.core.mail import EmailMessage
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from catalog.utils import (
    experience_option_variant_snapshot,
    experience_short_description_i18n,
    experience_title_i18n,
    get_experience_cover_url,
    get_partner_snapshot,
)

from .models import (
    Certificate,
    CertificateActivation,
    EmailTemplate,
    NoShowReason,
    PartnerAccessToken,
    PartnerActivationEventLog,
    PartnerPayoutStatus,
)
from .utils import compute_certificate_expires_at


class CertificateAdminForm(forms.ModelForm):
    """Админ-форма сертификата.

    Делает `expires_at` необязательным: если оператор оставил его пустым,
    автоматически рассчитываем как `valid_from + 12 месяцев`
    (тем же хелпером, что используется в checkout).
    """

    class Meta:
        model = Certificate
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "expires_at" in self.fields:
            self.fields["expires_at"].required = False
            self.fields["expires_at"].help_text = (
                "Если оставить пустым — будет рассчитано как «действителен с» + 12 месяцев."
            )

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("expires_at"):
            valid_from = cleaned.get("valid_from") or timezone.now()
            cleaned["expires_at"] = compute_certificate_expires_at(valid_from)
        return cleaned


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    form = CertificateAdminForm
    list_display = (
        'public_id',
        'balance_gel',
        'initial_amount_gel',
        'is_expired',
        'expires_at',
        'gifted_experience',
        'selected_experience',
    )
    list_filter = ('expires_at',)
    search_fields = ('public_id', 'sender_message')
    readonly_fields = ('id', 'public_id', 'is_expired')

    fieldsets = (
        ('Основная информация', {
            'fields': ('id', 'public_id', 'is_expired')
        }),
        ('Баланс', {
            'fields': ('initial_amount_gel', 'balance_gel')
        }),
        ('Сроки', {
            'fields': ('valid_from', 'expires_at')
        }),
        ('Услуги', {
            'fields': (
                'gifted_experience',
                'gifted_experience_person_count',
                'selected_experience',
                'selected_experience_person_count',
                'gifted_experience_was_replaced',
            )
        }),
        ('Получатель', {
            'fields': ('recipient_name', 'sender_message')
        }),
    )

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        now = timezone.now()
        initial.setdefault('valid_from', now)
        initial.setdefault('expires_at', compute_certificate_expires_at(now))
        return initial

    def save_model(self, request, obj, form, change):
        # Заполняем snapshot-поля услуги по аналогии с checkout-flow
        # (см. payments/services/certificates.py::create_certificate_for_paid_order),
        # чтобы PDF и письма не зависели от live-правок Experience и корректно
        # подхватывали обложку (cover_image приоритетнее legacy cover_image_url).
        gifted = obj.gifted_experience
        if gifted is not None:
            if not obj.gifted_experience_title_i18n:
                obj.gifted_experience_title_i18n = experience_title_i18n(gifted)
            if not obj.gifted_experience_short_description_i18n:
                obj.gifted_experience_short_description_i18n = experience_short_description_i18n(gifted)
            if not (obj.gifted_experience_cover_image_url or "").strip():
                obj.gifted_experience_cover_image_url = get_experience_cover_url(gifted)
            # Snapshot партнёра (продавец в инвойсе) — как в checkout-flow.
            if not (obj.partner_name or "").strip():
                partner_snapshot = get_partner_snapshot(gifted)
                obj.partner_name = partner_snapshot["partner_name"]
                if not (obj.partner_legal_name or "").strip():
                    obj.partner_legal_name = partner_snapshot["partner_legal_name"]
                if not (obj.partner_tax_id or "").strip():
                    obj.partner_tax_id = partner_snapshot["partner_tax_id"]
            # Snapshot цены подаренной услуги (фиксируется при покупке).
            if obj.gifted_experience_price_gel is None:
                obj.gifted_experience_price_gel = gifted.price_gel

        # selected_experience по умолчанию совпадает с gifted (см. Certificate.save).
        # Snapshot выбранной услуги нужен для следующей активации; если оператор
        # явно выбрал другую — берём её данные, иначе зеркалим gifted.
        selected = obj.selected_experience or gifted
        if selected is not None:
            if not obj.selected_experience_title_i18n:
                obj.selected_experience_title_i18n = experience_title_i18n(selected)
            if not obj.selected_experience_short_description_i18n:
                obj.selected_experience_short_description_i18n = experience_short_description_i18n(selected)
            if not (obj.selected_experience_cover_image_url or "").strip():
                obj.selected_experience_cover_image_url = get_experience_cover_url(selected)
            # Зафиксированная цена выбранной услуги (option-цена приоритетнее).
            if obj.selected_experience_price_gel is None:
                obj.selected_experience_price_gel = (
                    obj.selected_experience_option.price_gel
                    if obj.selected_experience_option_id
                    else selected.price_gel
                )
            # Снапшот комбинации — по тому же правилу «не перезаписывать заполненное».
            if not obj.selected_experience_variant_snapshot and obj.selected_experience_option_id:
                obj.selected_experience_variant_snapshot = experience_option_variant_snapshot(
                    obj.selected_experience_option
                )

        # Количество человек: при создании зеркалим selected из gifted (как в
        # checkout), при редактировании — уважаем то, что оператор поставил в
        # форме selected_experience_person_count (может отличаться от gifted,
        # например если услугу заменили и она рассчитана на другое число).
        if not change:
            obj.selected_experience_person_count = obj.gifted_experience_person_count
            if not obj.gifted_experience_variant_snapshot:
                obj.gifted_experience_variant_snapshot = obj.selected_experience_variant_snapshot

        super().save_model(request, obj, form, change)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'gifted_experience',
            'selected_experience'
        )


@admin.register(CertificateActivation)
class CertificateActivationAdmin(admin.ModelAdmin):
    list_display = (
        'redemption_code',
        'certificate',
        'partner',
        'experience',
        'status',
        'locked_price_gel',
        'partner_payout_status',
        'partner_payout_paid_at',
        'activated_at',
        'booking_confirmed_at',
        'booking_declined_at',
        'redeemed_at',
        'no_show_at',
        'dispute_status',
    )
    list_filter = (
        'partner_payout_status',
        'status',
        'experience__partner',
        'activated_at',
        'booking_confirmed_at',
        'redeemed_at',
        'no_show_at',
        'dispute_status',
    )
    search_fields = ('redemption_code', 'certificate__public_id')
    actions = (
        'mark_payout_due',
        'mark_payout_paid',
        'mark_payout_hold',
        'mark_payout_not_due',
    )
    readonly_fields = (
        'id',
        'redemption_code',
        'activated_at',
        'booking_confirmed_at',
        'booking_confirmed_meta',
        'booking_declined_at',
        'booking_declined_meta',
        'redeemed_at',
        'redeemed_meta',
        'no_show_at',
        'no_show_meta',
        'balance_consumed_at',
    )
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('id', 'certificate', 'experience', 'status')
        }),
        ('Выплата партнёру', {
            'fields': (
                'partner_payout_status',
                'partner_payout_paid_at',
                'partner_payout_reference',
                'partner_payout_notes',
                'partner_payout_receipt',
            )
        }),
        ('Детали активации', {
            'fields': ('locked_price_gel', 'redemption_code')
        }),
        ('Бронирование', {
            'fields': (
                'booking_confirmed_at',
                'booking_confirmed_meta',
                'booking_declined_at',
                'booking_declined_reason',
                'booking_declined_meta',
            )
        }),
        ('Завершение', {
            'fields': (
                'redeemed_at',
                'redeemed_meta',
                'no_show_at',
                'no_show_reason',
                'no_show_comment',
                'no_show_meta',
                'balance_consumed_at',
            )
        }),
        ('Споры', {
            'fields': ('dispute_status', 'dispute_notes')
        }),
        ('Временные метки', {
            'fields': ('activated_at',)
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'certificate',
            'experience',
            'experience__partner',
            'no_show_reason',
        )

    @admin.display(description='Партнёр', ordering='experience__partner__name')
    def partner(self, obj):
        return getattr(obj.experience, 'partner', None)

    @admin.action(description='Выплата: к выплате')
    def mark_payout_due(self, request, queryset):
        queryset.update(
            partner_payout_status=PartnerPayoutStatus.DUE,
            partner_payout_paid_at=None,
        )

    @admin.action(description='Выплата: выплачено')
    def mark_payout_paid(self, request, queryset):
        queryset.update(
            partner_payout_status=PartnerPayoutStatus.PAID,
            partner_payout_paid_at=timezone.now(),
        )

    @admin.action(description='Выплата: hold')
    def mark_payout_hold(self, request, queryset):
        queryset.update(
            partner_payout_status=PartnerPayoutStatus.HOLD,
            partner_payout_paid_at=None,
        )

    @admin.action(description='Выплата: не требуется')
    def mark_payout_not_due(self, request, queryset):
        queryset.update(
            partner_payout_status=PartnerPayoutStatus.NOT_DUE,
            partner_payout_paid_at=None,
        )


@admin.register(NoShowReason)
class NoShowReasonAdmin(admin.ModelAdmin):
    list_display = ('code', 'is_active', 'requires_comment', 'sort_order', 'updated_at')
    list_filter = ('is_active', 'requires_comment')
    search_fields = ('code',)
    ordering = ('sort_order', 'code')


@admin.register(PartnerAccessToken)
class PartnerAccessTokenAdmin(admin.ModelAdmin):
    list_display = ('activation', 'created_at', 'expires_at', 'last_used_at', 'revoked_at')
    list_filter = ('created_at', 'expires_at', 'revoked_at')
    search_fields = ('activation__redemption_code', 'activation__certificate__public_id')
    readonly_fields = ('token_hash', 'token_salt', 'created_at', 'last_used_at')


@admin.register(PartnerActivationEventLog)
class PartnerActivationEventLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'result', 'activation', 'ip', 'created_at')
    list_filter = ('action', 'result', 'created_at')
    search_fields = ('activation__redemption_code', 'activation__certificate__public_id', 'ip', 'user_agent')
    readonly_fields = ('activation', 'action', 'result', 'ip', 'user_agent', 'details', 'created_at')


EMAIL_TEMPLATE_DESCRIPTION = mark_safe(  # noqa: S308 — контент статический, HTML безопасен.
    '<p>Одна запись — одно письмо (<strong>subject</strong> + '
    '<strong>body</strong>) для пары <code>(kind, locale)</code>. '
    'Плейсхолдеры в фигурных скобках работают и в теме, и в теле. '
    'Если оставить поле пустым или удалить запись — применяется '
    'значение по умолчанию из кода.</p>'
    '<p><strong>Получателю сертификата</strong> — доступные плейсхолдеры:</p>'
    '<ul style="margin-left: 1em;">'
    '<li><code>{greeting}</code> — приветствие «Здравствуйте, Аня!\\n\\n» '
    'если у сертификата задано имя получателя; если имени нет — пустая строка. '
    'Блок уже содержит перевод строки в конце, отдельный <code>\\n\\n</code> '
    'добавлять не нужно.</li>'
    '<li><code>{experience_line}</code> — строка «Услуга: Прыжок с парашютом в '
    'тандеме\\n» (с переводом строки в конце) если услуга известна; иначе пусто.</li>'
    '<li><code>{experience_title}</code> — только название услуги без «Услуга:» '
    'префикса, например <em>«Прыжок с парашютом в тандеме с 4000 метров»</em>. '
    'Удобно, если в шаблоне хочется обернуть название по-своему.</li>'
    '<li><code>{short_code}</code> — номер сертификата, например '
    '<em>«EX-276165»</em>. Короткий человекочитаемый идентификатор, '
    'совпадает с номером в PDF-сертификате и инвойсе.</li>'
    '<li><code>{amount}</code> — стоимость услуги как число, например '
    '<em>«300»</em>. Символ валюты <code>₾</code> добавляй сам в шаблоне.</li>'
    '<li><code>{valid_from}</code> — дата и время начала действия, '
    'например <em>«2026-05-01 12:00»</em>.</li>'
    '<li><code>{url}</code> — полная ссылка на сертификат, '
    'например <em>«https://expera.ge/ru/certificates/0b9c…»</em>.</li>'
    '<li><code>{sender_message_block}</code> — целый блок «\\nПоздравительный '
    'текст:\\n{sender_message}\\n», если покупатель оставил поздравление. '
    'Если поздравление пусто — пустая строка, блок схлопывается.</li>'
    '</ul>'
    '<p><strong>Покупателю сертификата</strong> — доступные плейсхолдеры:</p>'
    '<ul style="margin-left: 1em;">'
    '<li><code>{short_code}</code> — номер сертификата, '
    'например <em>«EX-276165»</em>.</li>'
    '<li><code>{valid_from}</code> — когда получателю уйдёт письмо, '
    'например <em>«2026-05-01 12:00»</em>.</li>'
    '<li><code>{url}</code> — полная ссылка на сертификат.</li>'
    '</ul>'
    '<p><strong>Получателю: сертификат скоро истекает</strong> — плейсхолдеры:</p>'
    '<ul style="margin-left: 1em;">'
    '<li><code>{greeting}</code>, <code>{short_code}</code>, '
    '<code>{experience_title}</code>, <code>{url}</code> — как выше.</li>'
    '<li><code>{partner_name}</code> — название партнёра.</li>'
    '<li><code>{expires_at}</code> — дата окончания срока действия.</li>'
    '<li><code>{support_email}</code> — email поддержки.</li>'
    '</ul>'
    '<p>Опечатка в названии плейсхолдера не ломает отправку — '
    'неизвестный ключ просто заменяется пустой строкой.</p>'
    '<p><strong>Пример шаблона для получателя</strong> (ru):</p>'
    '<p><em>Subject:</em> <code>Expera — ваш подарочный сертификат</code></p>'
    '<pre style="background: rgba(0,0,0,0.05); padding: 8px; '
    'white-space: pre-wrap; margin-left: 1em;">'
    '{greeting}'
    'Ваш подарочный сертификат Expera готов.\n'
    '\n'
    '{experience_line}'
    'Номер сертификата: {short_code}\n'
    'Стоимость услуги: {amount} ₾\n'
    'Действует с: {valid_from}\n'
    'Ссылка на сертификат: {url}\n'
    '{sender_message_block}'
    '</pre>'
    '<p><strong>Пример шаблона для покупателя</strong> (ru):</p>'
    '<p><em>Subject:</em> <code>Expera — покупка сертификата подтверждена</code></p>'
    '<pre style="background: rgba(0,0,0,0.05); padding: 8px; '
    'white-space: pre-wrap; margin-left: 1em;">'
    'Покупка подарочного сертификата Expera подтверждена.\n'
    '\n'
    'Номер сертификата: {short_code}\n'
    'Получателю письмо будет отправлено: {valid_from}\n'
    'Ссылка на сертификат (будет доступна с начала действия): {url}\n'
    '\n'
    'В приложении: PDF-инвойс об оплате и копия сертификата.'
    '</pre>'
)


def _sample_email_context(kind: str, locale: str) -> dict[str, str]:
    """Примерные значения плейсхолдеров для preview/тестовой отправки (по виду письма).

    Возвращается superset ключей для всех видов писем — недостающие ключи в
    конкретном шаблоне тихо игнорируются (silent fallback в рендере), так что
    один и тот же словарь безопасно подходит любому kind.
    """
    from certificates.tasks import (
        _RECIPIENT_EXPERIENCE_LINE_TEMPLATES,
        _RECIPIENT_GREETING_TEMPLATES,
    )

    safe_locale = locale if locale in ('ru', 'en', 'ka') else 'ru'
    experience_title = 'Прыжок с парашютом в тандеме'
    greeting = _RECIPIENT_GREETING_TEMPLATES[safe_locale].format(name='Anna')
    experience_line = _RECIPIENT_EXPERIENCE_LINE_TEMPLATES[safe_locale].format(title=experience_title)
    sender_message_block = {
        'ru': '\nПоздравительный текст:\nС днём рождения!\n',
        'en': '\nGift message:\nHappy birthday!\n',
        'ka': '\nმისალოცი ტექსტი:\nგილოცავ!\n',
    }[safe_locale]

    return {
        # recipient_certificate / pre_expiry_certificate
        'greeting': greeting,
        'experience_line': experience_line,
        'experience_title': experience_title,
        'short_code': 'EX-276165',
        'amount': '300',
        'valid_from': '2026-05-01 12:00',
        'expires_at': '2026-06-01 12:00',
        'url': 'https://expera.ge/ru/certificates/0b9c1f2e-sample',
        'sender_message_block': sender_message_block,
        'partner_name': 'Acme Spa',
        'support_email': getattr(settings, 'SUPPORT_EMAIL', 'support@expera.ge'),
        # partner_agreement_signed
        'name': 'Anna',
        'company': 'Acme LLC',
        'date': '01.05.2026',
        'operator_legal_name': 'ИП Оператор',
        'platform_name': 'Expera',
        'operator_name': 'ИП Оператор (Expera)',
    }


def _render_email_for_preview(kind: str, locale: str) -> dict[str, str]:
    """Рендерит письмо примерными данными через тот же код, что и боевая отправка."""
    context = _sample_email_context(kind, locale)
    if kind == 'partner_agreement_signed':
        from agreements.tasks import _render_agreement_email

        return _render_agreement_email(locale=locale, context=context)

    from certificates.tasks import render_email_template

    return render_email_template(kind=kind, locale=locale, context=context)


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ('kind', 'locale', 'subject_preview', 'updated_at')
    list_filter = ('kind', 'locale')
    search_fields = ('subject', 'body')
    readonly_fields = ('preview_actions', 'created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('kind', 'locale', 'subject', 'body'),
            'description': EMAIL_TEMPLATE_DESCRIPTION,
        }),
        ('Предпросмотр и тест', {
            'fields': ('preview_actions',),
            'description': (
                'Открой предпросмотр, чтобы увидеть письмо с примерными данными '
                'и отправить тестовую копию себе на почту. Доступно после сохранения.'
            ),
        }),
        ('Служебное', {
            'classes': ('collapse',),
            'fields': ('created_at', 'updated_at'),
        }),
    )

    def subject_preview(self, obj: EmailTemplate) -> str:
        value = (obj.subject or '').strip()
        if len(value) <= 80:
            return value
        return f'{value[:77]}…'

    subject_preview.short_description = 'Subject'

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                '<path:object_id>/preview/',
                self.admin_site.admin_view(self.preview_view),
                name='certificates_emailtemplate_preview',
            ),
            path(
                '<path:object_id>/send-test/',
                self.admin_site.admin_view(self.send_test_view),
                name='certificates_emailtemplate_send_test',
            ),
        ]
        return custom + urls

    @admin.display(description='Предпросмотр и тестовая отправка')
    def preview_actions(self, obj: EmailTemplate):
        if not obj or not obj.pk:
            return 'Доступно после сохранения записи.'
        url = reverse('admin:certificates_emailtemplate_preview', args=[obj.pk])
        return format_html(
            '<a class="button" href="{0}" target="_blank" rel="noreferrer">'
            'Открыть предпросмотр</a>',
            url,
        )

    def preview_view(self, request, object_id):
        template = self.get_object(request, object_id)
        if template is None:
            messages.error(request, 'Шаблон не найден.')
            return redirect('admin:certificates_emailtemplate_changelist')

        rendered = _render_email_for_preview(template.kind, template.locale)
        default_to = (getattr(request.user, 'email', '') or '').strip()
        context = {
            **self.admin_site.each_context(request),
            'title': f'Предпросмотр письма: {template.get_kind_display()} ({template.locale})',
            'original': template,
            'opts': self.model._meta,
            'rendered_subject': rendered['subject'],
            'rendered_body': rendered['body'],
            'default_to': default_to,
            'send_test_url': reverse(
                'admin:certificates_emailtemplate_send_test', args=[template.pk]
            ),
            'change_url': reverse(
                'admin:certificates_emailtemplate_change', args=[template.pk]
            ),
        }
        return TemplateResponse(
            request, 'admin/certificates/emailtemplate/preview.html', context
        )

    def send_test_view(self, request, object_id):
        template = self.get_object(request, object_id)
        if template is None:
            messages.error(request, 'Шаблон не найден.')
            return redirect('admin:certificates_emailtemplate_changelist')

        preview_url = reverse(
            'admin:certificates_emailtemplate_preview', args=[template.pk]
        )
        if request.method != 'POST':
            return redirect(preview_url)

        recipient = (request.POST.get('to') or '').strip()
        if not recipient:
            recipient = (getattr(request.user, 'email', '') or '').strip()
        if not recipient:
            messages.error(request, 'Укажите email для тестовой отправки.')
            return redirect(preview_url)

        rendered = _render_email_for_preview(template.kind, template.locale)
        email = EmailMessage(
            subject=f'[ТЕСТ] {rendered["subject"]}',
            body=rendered['body'],
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@expera.ge'),
            to=[recipient],
        )
        try:
            email.send(fail_silently=False)
        except Exception as exc:  # noqa: BLE001 — показать оператору причину в админке.
            messages.error(request, f'Не удалось отправить: {exc}')
            return redirect(preview_url)

        messages.success(request, f'Тестовое письмо отправлено на {recipient}.')
        return redirect(preview_url)

from datetime import timedelta

from django.contrib import admin
from django.db.models import Count, Q
from django.utils import timezone
from modeltranslation.admin import TranslationAdmin

from suggestions.models import ContactRequest, Suggestion, SuggestionVote


@admin.register(Suggestion)
class SuggestionAdmin(TranslationAdmin):
    exclude = ("title_normalized",)
    list_display = (
        "title",
        "category",
        "experience",
        "status",
        "source",
        "is_public",
        "votes_count",
        "votes_recent_count",
        "updated_at",
    )
    list_filter = ("status", "source", "is_public", "category", "city")
    search_fields = (
        "title",
        "title_ru",
        "title_en",
        "title_ka",
        "description",
        "description_ru",
        "description_en",
        "description_ka",
        "experience__title",
    )
    raw_id_fields = ("experience",)
    readonly_fields = ("title_normalized",)

    actions = [
        "publish",
        "unpublish",
        "mark_planned",
        "mark_added",
        "mark_rejected",
        "mark_duplicate",
    ]

    def get_queryset(self, request):
        now = timezone.now()
        window_start = now - timedelta(days=30)
        return (
            super()
            .get_queryset(request)
            .select_related("experience", "category", "city")
            .annotate(
                votes_count_value=Count("votes"),
                votes_recent_value=Count(
                    "votes",
                    filter=Q(votes__created_at__gte=window_start),
                ),
            )
        )

    @admin.display(description="Голоса (всего)")
    def votes_count(self, obj):
        return getattr(obj, "votes_count_value", 0)

    @admin.display(description="Голоса (30д)")
    def votes_recent_count(self, obj):
        return getattr(obj, "votes_recent_value", 0)

    @admin.action(description="Опубликовать")
    def publish(self, request, queryset):
        queryset.update(is_public=True)

    @admin.action(description="Снять с публикации")
    def unpublish(self, request, queryset):
        queryset.update(is_public=False)

    @admin.action(description="Отметить как Planned")
    def mark_planned(self, request, queryset):
        queryset.update(status="planned")

    @admin.action(description="Отметить как Added")
    def mark_added(self, request, queryset):
        queryset.update(status="added")

    @admin.action(description="Отклонить")
    def mark_rejected(self, request, queryset):
        queryset.update(status="rejected")

    @admin.action(description="Отклонить как дубликат")
    def mark_duplicate(self, request, queryset):
        queryset.update(status="rejected", is_public=False)

    def save_model(self, request, obj, form, change):
        if not change and obj.source == "user_submitted":
            obj.source = "admin_seeded"
        super().save_model(request, obj, form, change)


@admin.register(SuggestionVote)
class SuggestionVoteAdmin(admin.ModelAdmin):
    list_display = ("suggestion", "anon_id", "created_at")
    list_filter = ("suggestion", "created_at")
    search_fields = ("anon_id", "suggestion__title")
    readonly_fields = ("id", "suggestion", "anon_id", "ip_hash", "ua_hash", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ContactRequest)
class ContactRequestAdmin(admin.ModelAdmin):
    list_display = ("created_at", "is_resolved", "request_type", "name", "email", "locale")
    list_filter = ("is_resolved", "request_type", "locale", "created_at")
    search_fields = ("name", "email", "message")
    actions = [
        "mark_resolved",
        "mark_unresolved",
    ]
    readonly_fields = (
        "id",
        "created_at",
        "name",
        "email",
        "request_type",
        "message",
        "locale",
        "ip_address",
        "user_agent",
        "resolved_at",
        "certificate_public_id",
        "purchase_email",
        "purchase_date",
        "purchase_amount_gel",
        "refund_reason_category",
        "company_name",
        "company_website",
        "company_phone",
        "company_city",
        "service_category",
    )

    fieldsets = (
        (
            "Статус",
            {
                "fields": (
                    "is_resolved",
                    "resolved_at",
                    "admin_notes",
                )
            },
        ),
        (
            "Данные обращения",
            {
                "fields": (
                    "id",
                    "created_at",
                    "name",
                    "email",
                    "request_type",
                    "message",
                    "locale",
                    "ip_address",
                    "user_agent",
                )
            },
        ),
        (
            "Возврат средств (refund)",
            {
                "classes": ("collapse",),
                "fields": (
                    "certificate_public_id",
                    "purchase_email",
                    "purchase_date",
                    "purchase_amount_gel",
                    "refund_reason_category",
                ),
            },
        ),
        (
            "Партнёрская заявка",
            {
                "classes": ("collapse",),
                "fields": (
                    "company_name",
                    "company_website",
                    "company_phone",
                    "company_city",
                    "service_category",
                ),
            },
        ),
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return True

    @admin.action(description="Отметить как решено")
    def mark_resolved(self, request, queryset):
        queryset.update(is_resolved=True, resolved_at=timezone.now())

    @admin.action(description="Снять отметку решено")
    def mark_unresolved(self, request, queryset):
        queryset.update(is_resolved=False, resolved_at=None)

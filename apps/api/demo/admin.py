from django.contrib import admin

from demo.models import DemoLink


@admin.register(DemoLink)
class DemoLinkAdmin(admin.ModelAdmin):
    list_display = ("key", "group", "path", "sort_order")
    list_filter = ("group",)

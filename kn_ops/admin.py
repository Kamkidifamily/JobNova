from django.contrib import admin

from .models import OpsEvent, OpsSettings


@admin.register(OpsSettings)
class OpsSettingsAdmin(admin.ModelAdmin):
    list_display = ("maintenance", "announcement", "updated_by", "updated_at")


@admin.register(OpsEvent)
class OpsEventAdmin(admin.ModelAdmin):
    list_display = ("created", "kind", "message", "user", "ip", "path")
    list_filter = ("kind",)
    search_fields = ("message", "user", "ip", "path")
    readonly_fields = [f.name for f in OpsEvent._meta.fields]
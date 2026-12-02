from django.contrib import admin

from .models import OutboxEmail


@admin.register(OutboxEmail)
class OutboxEmailAdmin(admin.ModelAdmin):
    list_display = ("subject", "to", "created", "delivered", "error")
    list_filter = ("delivered",)
    search_fields = ("to", "subject", "body")
    readonly_fields = ("to", "subject", "body", "created", "delivered", "error")
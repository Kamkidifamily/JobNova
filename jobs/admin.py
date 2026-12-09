from django.contrib import admin
from .models import Application, CVTemplate, Job, JobClick, JobSource, PasswordRecoveryCode, ProfileLink, Referee, SavedDocument, SavedSearch, UserProfile

@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("title", "company", "location", "continent", "source", "posted_at", "deadline", "is_active")
    search_fields = ("title", "company", "description", "requirements")
    list_filter = ("continent", "source", "work_mode", "is_active")
    list_select_related = ("source",)

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "full_name", "location", "theme", "updated_at")
    search_fields = ("user__username", "user__email", "full_name", "phone")

admin.site.register([Application, CVTemplate, JobSource, SavedSearch, ProfileLink, Referee, SavedDocument, JobClick, PasswordRecoveryCode])
admin.site.site_header = "KaziNova administration"
admin.site.site_title = "KaziNova admin"

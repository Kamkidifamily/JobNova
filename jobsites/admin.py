from django.contrib import admin

from .models import Category, JobLink, JobSite, SiteListing


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "color")
    list_filter = ("owner",)


@admin.register(JobSite)
class JobSiteAdmin(admin.ModelAdmin):
    list_display = ("name", "url", "group", "is_global", "owner", "last_scanned", "last_status")
    list_filter = ("is_global", "group")
    search_fields = ("name", "url")


@admin.register(SiteListing)
class SiteListingAdmin(admin.ModelAdmin):
    list_display = ("title", "site", "found_at")
    search_fields = ("title", "url")


@admin.register(JobLink)
class JobLinkAdmin(admin.ModelAdmin):
    list_display = ("title", "company", "group", "deadline", "owner", "created")
    list_filter = ("group",)
    search_fields = ("title", "company", "url")
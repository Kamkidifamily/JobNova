from urllib.parse import urlparse

from django.conf import settings
from django.db import models
from django.utils import timezone

CATEGORIES = [
    ("kenya", "Kenya"), ("africa", "Africa"), ("global", "Global"), ("remote", "Remote"),
    ("ngo", "NGO / UN"), ("government", "Government"), ("company", "Company careers"), ("other", "Other"),
]
DEFAULT_GROUPS = ["Kenya", "Africa", "Global", "Remote", "NGO / UN", "Government",
                  "Company careers", "Internships", "Other"]
COLORS = ["teal", "coral", "amber", "violet", "blue", "green", "rose", "slate"]


class Category(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.CASCADE, related_name="link_categories")
    name = models.CharField(max_length=40)
    color = models.CharField(max_length=10, default="teal")

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"
        constraints = [models.UniqueConstraint(fields=["owner", "name"], name="uniq_owner_category")]

    def __str__(self):
        return self.name


def _domain(url):
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


class JobSite(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.CASCADE, related_name="job_sites")
    name = models.CharField(max_length=120, blank=True)
    url = models.URLField(max_length=500)
    category = models.CharField(max_length=20, choices=CATEGORIES, default="other")
    group = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="sites")
    is_global = models.BooleanField(default=False, help_text="Visible to every user")
    last_scanned = models.DateTimeField(null=True, blank=True)
    last_status = models.CharField(max_length=200, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        indexes = [models.Index(fields=["owner", "is_global"])]

    def __str__(self):
        return self.name or self.domain

    @property
    def domain(self):
        return _domain(self.url)

    @property
    def group_name(self):
        return self.group.name if self.group_id else self.get_category_display()


class SiteListing(models.Model):
    site = models.ForeignKey(JobSite, on_delete=models.CASCADE, related_name="listings")
    title = models.CharField(max_length=300)
    url = models.URLField(max_length=800)
    found_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-found_at"]
        constraints = [models.UniqueConstraint(fields=["site", "url"], name="uniq_site_listing_url")]
        indexes = [models.Index(fields=["-found_at"])]

    def __str__(self):
        return self.title


class JobLink(models.Model):
    """A single job advert the user pasted in by hand."""
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="job_links")
    url = models.URLField(max_length=800)
    title = models.CharField(max_length=300, blank=True)
    company = models.CharField(max_length=150, blank=True)
    location = models.CharField(max_length=120, blank=True)
    group = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="links")
    deadline = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True, max_length=2000)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]
        indexes = [models.Index(fields=["owner", "-created"])]
        constraints = [models.UniqueConstraint(fields=["owner", "url"], name="uniq_owner_joblink")]

    def __str__(self):
        return self.title or self.url

    @property
    def domain(self):
        return _domain(self.url)
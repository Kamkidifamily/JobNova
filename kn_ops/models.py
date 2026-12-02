import random
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.db import models
from django.utils import timezone

CACHE_KEY = "kn_ops_settings_v1"


class OpsSettings(models.Model):
    LEVELS = [("info", "Information"), ("success", "Good news"), ("warning", "Warning")]
    maintenance = models.BooleanField(default=False)
    maintenance_message = models.CharField(max_length=300, blank=True,
                                           default="We are updating KaziNova. Please check back in a few minutes.")
    announcement = models.CharField(max_length=300, blank=True)
    announcement_level = models.CharField(max_length=10, choices=LEVELS, default="info")
    updated_by = models.CharField(max_length=150, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = verbose_name_plural = "Site switches"

    def save(self, *a, **kw):
        self.pk = 1
        super().save(*a, **kw)
        cache.delete(CACHE_KEY)

    @classmethod
    def get(cls):
        s = cache.get(CACHE_KEY)
        if s is None:
            try:
                s, _ = cls.objects.get_or_create(pk=1)
            except Exception:  # table not migrated yet
                return cls(pk=1)
            cache.set(CACHE_KEY, s, 15)
        return s


class OpsEvent(models.Model):
    KINDS = [("error", "Error"), ("admin", "Admin action"), ("security", "Security")]
    kind = models.CharField(max_length=10, choices=KINDS, db_index=True)
    message = models.CharField(max_length=500)
    detail = models.TextField(blank=True)
    path = models.CharField(max_length=300, blank=True)
    user = models.CharField(max_length=150, blank=True)
    ip = models.CharField(max_length=64, blank=True)
    created = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return "[%s] %s" % (self.kind, self.message)

    @classmethod
    def record(cls, kind, message, request=None, detail="", user=""):
        try:
            ip, path = "", ""
            if request is not None:
                ip = (request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
                      or request.META.get("REMOTE_ADDR", ""))[:64]
                path = request.get_full_path()[:300]
                u = getattr(request, "user", None)
                if not user and u is not None and u.is_authenticated:
                    user = u.get_username()
            cls.objects.create(kind=kind, message=str(message)[:500], detail=detail[:20000],
                               path=path, user=str(user)[:150], ip=ip)
            if random.random() < 0.02:
                cls.objects.filter(created__lt=timezone.now() - timedelta(days=90)).delete()
        except Exception:
            pass
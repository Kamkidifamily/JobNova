from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="kn_profile")
    phone = models.CharField(max_length=30, blank=True)
    headline = models.CharField(max_length=120, blank=True)
    location = models.CharField(max_length=120, blank=True)
    bio = models.TextField(max_length=1000, blank=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "Profile of %s" % self.user
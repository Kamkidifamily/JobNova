import re

from django.db import models

URL_RE = re.compile(r"https?://[^\s<>\"']+")


class OutboxEmail(models.Model):
    to = models.CharField(max_length=500)
    subject = models.CharField(max_length=300)
    body = models.TextField()
    created = models.DateTimeField(auto_now_add=True, db_index=True)
    delivered = models.BooleanField(default=False)
    error = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return "%s -> %s" % (self.subject, self.to)

    @property
    def links(self):
        return URL_RE.findall(self.body)[:3]

    @property
    def is_reset(self):
        s = (self.subject + " " + self.body[:400]).lower()
        return "password" in s and ("reset" in s or "recover" in s)
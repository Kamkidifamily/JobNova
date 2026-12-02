from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone


class Command(BaseCommand):
    help = "Show how many users KaziNova has and list them."

    def handle(self, *args, **o):
        U = get_user_model()
        now = timezone.now()
        qs = U.objects.order_by("-date_joined")
        self.stdout.write(self.style.SUCCESS(
            "Total: %d | Active: %d | New (7 days): %d | Logged in (24h): %d | Staff: %d" % (
                qs.count(), qs.filter(is_active=True).count(), qs.filter(date_joined__gte=now - timedelta(days=7)).count(),
                qs.filter(last_login__gte=now - timedelta(hours=24)).count(), qs.filter(is_staff=True).count())))
        self.stdout.write("%-22s %-32s %-17s %-17s %s" % ("Username", "Email", "Joined", "Last login", "Status"))
        for u in qs[:200]:
            self.stdout.write("%-22s %-32s %-17s %-17s %s" % (
                u.get_username()[:22], (u.email or "-")[:32], u.date_joined.strftime("%Y-%m-%d %H:%M"),
                u.last_login.strftime("%Y-%m-%d %H:%M") if u.last_login else "never",
                ("staff " if u.is_staff else "") + ("active" if u.is_active else "BLOCKED")))
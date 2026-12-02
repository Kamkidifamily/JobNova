from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.urls import NoReverseMatch, reverse


class Command(BaseCommand):
    help = "Show where the admin pages are and which accounts can open them."

    def handle(self, *a, **o):
        host = "http://127.0.0.1:8000"
        self.stdout.write(self.style.SUCCESS("\nKaziNova admin pages"))
        rows = [("Control centre (start here)", "kn_ops:hub"), ("Users", "staffdesk:users"),
                ("Email outbox", "staffdesk:outbox"), ("Django database admin", "admin:index"),
                ("Public status page", "kn_ops:status")]
        for label, name in rows:
            try:
                self.stdout.write("  %-30s %s%s" % (label, host, reverse(name)))
            except NoReverseMatch:
                self.stdout.write("  %-30s (not installed)" % label)
        U = get_user_model()
        staff = U.objects.filter(is_staff=True).order_by("username")
        self.stdout.write(self.style.SUCCESS("\nAccounts that can open them (%d)" % staff.count()))
        for u in staff:
            self.stdout.write("  %-25s %-35s %s%s" % (u.get_username(), u.email or "-",
                              "owner" if u.is_superuser else "admin", "" if u.is_active else "  (BLOCKED)"))
        if not staff.exists():
            self.stdout.write(self.style.WARNING("  None. Run: python manage.py createsuperuser"))
        self.stdout.write("\n  Forgot the password?  python manage.py changepassword <username>")
        self.stdout.write("  Make an account admin: python manage.py kn_make_admin <username or email>\n")
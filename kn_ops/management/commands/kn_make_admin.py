from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Give an existing account full admin rights."

    def add_arguments(self, p):
        p.add_argument("who")

    def handle(self, *a, **o):
        U = get_user_model()
        u = U.objects.filter(username__iexact=o["who"]).first() or U.objects.filter(email__iexact=o["who"]).first()
        if not u:
            raise CommandError("No account called %s. Run kn_admin_info to list accounts." % o["who"])
        u.is_staff = u.is_superuser = u.is_active = True
        u.save(update_fields=["is_staff", "is_superuser", "is_active"])
        self.stdout.write(self.style.SUCCESS("%s is now an owner/admin. Sign in and open /staff/" % u.get_username()))
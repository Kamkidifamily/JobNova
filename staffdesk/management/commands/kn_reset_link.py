from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.management.base import BaseCommand, CommandError
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


class Command(BaseCommand):
    help = "Print a one-time password reset link for a user (username or email)."

    def add_arguments(self, p):
        p.add_argument("who")
        p.add_argument("--host", default="http://127.0.0.1:8000")

    def handle(self, *args, **o):
        U = get_user_model()
        u = U.objects.filter(username__iexact=o["who"]).first() or U.objects.filter(email__iexact=o["who"]).first()
        if not u:
            raise CommandError("No user called %s" % o["who"])
        path = reverse("staffdesk:reset_confirm", args=[urlsafe_base64_encode(force_bytes(u.pk)), default_token_generator.make_token(u)])
        self.stdout.write(self.style.SUCCESS("Reset link for %s (valid 3 days, one use):" % u.get_username()))
        self.stdout.write(o["host"].rstrip("/") + path)
"""Email backend that ALWAYS keeps a copy in the admin Outbox, then tries real delivery
(SMTP etc.) if one is configured. So password-reset links are never lost."""
from django.conf import settings
from django.core.mail import get_connection
from django.core.mail.backends.base import BaseEmailBackend


class OutboxBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        from .models import OutboxEmail
        if not email_messages:
            return 0
        real_path = getattr(settings, "KN_REAL_EMAIL_BACKEND", "")
        real = None
        if real_path:
            try:
                real = get_connection(real_path, fail_silently=False)
            except Exception:
                real = None
        sent = 0
        for msg in email_messages:
            body = msg.body or ""
            for alt in getattr(msg, "alternatives", []) or []:
                if not body and alt and alt[0]:
                    body = str(alt[0])
            rec = OutboxEmail.objects.create(to=", ".join(msg.to)[:500], subject=(msg.subject or "")[:300], body=body)
            if real is not None:
                try:
                    real.send_messages([msg])
                    rec.delivered = True
                except Exception as e:
                    rec.error = ("%s: %s" % (e.__class__.__name__, e))[:300]
                rec.save(update_fields=["delivered", "error"])
            sent += 1
        return sent
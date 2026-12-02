"""KaziNova: send email through Brevo's HTTPS API (port 443).
Render free web services block SMTP ports 25/465/587, so SMTP cannot work there."""
import base64
import logging
import os
from email.utils import parseaddr

import requests
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

log = logging.getLogger(__name__)
API = "https://api.brevo.com/v3/smtp/email"


def _addr(value):
    name, email = parseaddr(value or "")
    out = {"email": email}
    if name:
        out["name"] = name
    return out


class BrevoBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        key = os.environ.get("BREVO_API_KEY") or getattr(settings, "BREVO_API_KEY", "")
        if not key:
            if not self.fail_silently:
                raise RuntimeError("BREVO_API_KEY is not set")
            return 0
        sent = 0
        for msg in email_messages:
            payload = {
                "sender": _addr(msg.from_email or settings.DEFAULT_FROM_EMAIL),
                "to": [_addr(a) for a in msg.to],
                "subject": msg.subject or "(no subject)",
                "textContent": msg.body or " ",
            }
            if msg.cc:
                payload["cc"] = [_addr(a) for a in msg.cc]
            if msg.bcc:
                payload["bcc"] = [_addr(a) for a in msg.bcc]
            if msg.reply_to:
                payload["replyTo"] = _addr(msg.reply_to[0])
            for content, mime in getattr(msg, "alternatives", []) or []:
                if mime == "text/html":
                    payload["htmlContent"] = content
            atts = []
            for a in msg.attachments:
                if isinstance(a, tuple) and len(a) >= 2 and a[1] is not None:
                    data = a[1].encode() if isinstance(a[1], str) else a[1]
                    atts.append({"name": a[0] or "attachment", "content": base64.b64encode(data).decode()})
            if atts:
                payload["attachment"] = atts
            try:
                r = requests.post(API, json=payload, timeout=20,
                                  headers={"api-key": key, "accept": "application/json"})
                if r.status_code >= 300:
                    raise RuntimeError("Brevo %s: %s" % (r.status_code, r.text[:250]))
                sent += 1
            except Exception as e:
                log.warning("Email to %s failed: %s", msg.to, e)
                if not self.fail_silently:
                    raise
        return sent
from datetime import timedelta

from django.apps import apps
from django.conf import settings
from django.db import connection
from django.utils import timezone


def db_ok():
    try:
        with connection.cursor() as c:
            c.execute("SELECT 1")
        return True
    except Exception:
        return False


def last_sync():
    if not apps.is_installed("jobsites"):
        return None
    from django.db.models import Max
    from jobsites.models import JobSite
    return JobSite.objects.aggregate(m=Max("last_scanned"))["m"]


def health():
    """List of (ok, title, advice). ok: True / False / None (info)."""
    out = []
    out.append((db_ok(), "Database reachable", "The app cannot query its database."))
    out.append((not settings.DEBUG, "Debug mode off",
                "DEBUG is on. Fine on your PC, but set DJANGO_DEBUG=False before going public."))
    key = getattr(settings, "SECRET_KEY", "")
    out.append((len(key) >= 40 and not key.startswith("django-insecure"), "Strong secret key",
                "Generate a long random DJANGO_SECRET_KEY in .env before going public."))
    real = getattr(settings, "KN_REAL_EMAIL_BACKEND", "") or (
        settings.EMAIL_BACKEND if "smtp" in settings.EMAIL_BACKEND else "")
    out.append((bool(real), "Email delivery configured",
                "Emails are only saved to the outbox. Add SMTP settings to .env to deliver them."))
    engine = settings.DATABASES["default"]["ENGINE"]
    out.append(("sqlite" not in engine, "Production database",
                "SQLite is fine for testing; use PostgreSQL for many users."))
    out.append((bool(getattr(settings, "SESSION_COOKIE_SECURE", False)), "HTTPS-only cookies",
                "Turn on once the site runs on https://."))
    ls = last_sync()
    if ls is None and apps.is_installed("jobsites"):
        out.append((False, "Automatic job checks", "No job site has been checked yet. Run: python manage.py scan_jobsites"))
    elif ls is not None:
        ok = ls > timezone.now() - timedelta(hours=4)
        out.append((ok, "Automatic job checks running",
                    "Last check was %s ago. The 3-hourly GitHub job sync may have stopped - check GitHub > Actions." % _ago(ls)))
    return out


def _ago(dt):
    from django.utils.timesince import timesince
    return timesince(dt)
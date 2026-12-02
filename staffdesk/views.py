import csv
import secrets
import string
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.tokens import default_token_generator
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.http import require_POST

from .models import OutboxEmail

User = get_user_model()
staff_only = user_passes_test(lambda u: u.is_active and u.is_staff)


def _providers(user):
    try:
        return ", ".join(sorted({a.provider.title() for a in user.socialaccount_set.all()}))
    except Exception:
        return ""


@staff_only
def users(request):
    now = timezone.now()
    qs = User.objects.all().order_by("-date_joined")
    stats = {
        "total": qs.count(),
        "active": qs.filter(is_active=True).count(),
        "new7": qs.filter(date_joined__gte=now - timedelta(days=7)).count(),
        "online24": qs.filter(last_login__gte=now - timedelta(hours=24)).count(),
        "staff": qs.filter(is_staff=True).count(),
        "never": qs.filter(last_login__isnull=True).count(),
        "blocked": qs.filter(is_active=False).count(),
    }
    q = request.GET.get("q", "").strip()[:80]
    f = request.GET.get("f", "")
    if q:
        qs = qs.filter(Q(username__icontains=q) | Q(email__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
    if f == "new":
        qs = qs.filter(date_joined__gte=now - timedelta(days=7))
    elif f == "online":
        qs = qs.filter(last_login__gte=now - timedelta(hours=24))
    elif f == "inactive":
        qs = qs.filter(is_active=False)
    elif f == "never":
        qs = qs.filter(last_login__isnull=True)
    elif f == "staff":
        qs = qs.filter(is_staff=True)
    from django.apps import apps
    if apps.is_installed("allauth.socialaccount"):
        qs = qs.prefetch_related("socialaccount_set")
    page = Paginator(qs, 25).get_page(request.GET.get("page"))
    for u in page:
        u.kn_providers = _providers(u)
    resets = OutboxEmail.objects.all()[:8]
    return render(request, "staffdesk/users.html", {"page": page, "stats": stats, "q": q, "f": f, "resets": resets,
                                                     "reset_link": request.session.pop("kn_reset_link", None),
                                                     "temp_pw": request.session.pop("kn_temp_pw", None)})


@staff_only
@require_POST
def reset_link(request, pk):
    u = get_object_or_404(User, pk=pk)
    uid = urlsafe_base64_encode(force_bytes(u.pk))
    token = default_token_generator.make_token(u)
    link = request.build_absolute_uri(reverse("staffdesk:reset_confirm", args=[uid, token]))
    request.session["kn_reset_link"] = {"user": u.get_username(), "email": u.email, "link": link}
    return redirect(request.POST.get("next") or "staffdesk:users")


@staff_only
@require_POST
def temp_password(request, pk):
    u = get_object_or_404(User, pk=pk)
    if u.is_superuser and u.pk != request.user.pk:
        messages.error(request, "Use the Django admin to change another superuser's password.")
        return redirect("staffdesk:users")
    alphabet = string.ascii_letters + string.digits
    pw = "Kn-" + "".join(secrets.choice(alphabet) for _ in range(10)) + "!"
    u.set_password(pw)
    u.save(update_fields=["password"])
    request.session["kn_temp_pw"] = {"user": u.get_username(), "email": u.email, "pw": pw}
    return redirect(request.POST.get("next") or "staffdesk:users")


@staff_only
@require_POST
def toggle_active(request, pk):
    u = get_object_or_404(User, pk=pk)
    if u.pk == request.user.pk or u.is_superuser:
        messages.error(request, "You cannot deactivate yourself or a superuser here.")
    else:
        u.is_active = not u.is_active
        u.save(update_fields=["is_active"])
        messages.success(request, "%s is now %s." % (u.get_username(), "active" if u.is_active else "blocked"))
    return redirect(request.POST.get("next") or "staffdesk:users")


@staff_only
def export_csv(request):
    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = 'attachment; filename="kazinova-users-%s.csv"' % timezone.now().strftime("%Y%m%d")
    w = csv.writer(resp)
    w.writerow(["Username", "Email", "First name", "Last name", "Joined", "Last login", "Active", "Staff"])
    for u in User.objects.order_by("-date_joined").iterator():
        w.writerow([u.get_username(), u.email, u.first_name, u.last_name,
                    u.date_joined.strftime("%Y-%m-%d %H:%M"), u.last_login.strftime("%Y-%m-%d %H:%M") if u.last_login else "",
                    "Yes" if u.is_active else "No", "Yes" if u.is_staff else "No"])
    return resp


@staff_only
def outbox(request):
    qs = OutboxEmail.objects.all()
    if request.GET.get("f") == "reset":
        qs = qs.filter(Q(subject__icontains="password") | Q(body__icontains="password reset"))
    return render(request, "staffdesk/outbox.html", {"page": Paginator(qs, 25).get_page(request.GET.get("page")),
                                                      "f": request.GET.get("f", "")})


@staff_only
def outbox_detail(request, pk):
    return render(request, "staffdesk/outbox_detail.html", {"m": get_object_or_404(OutboxEmail, pk=pk)})


# --- KaziNova Step 7: admin control centre overview ---
import os as _os
from django.apps import apps as _apps
from django.conf import settings as _settings
from django.db.models import Count as _Count, Max as _Max
from django.db.models.functions import TruncDate as _TruncDate

_FAIL = ("Could not", "The site refused", "Check failed", "Private or", "That website")


@staff_only
def overview(request):
    now = timezone.now()
    day0 = timezone.localdate() - timedelta(days=29)
    rows = (User.objects.filter(date_joined__date__gte=day0).annotate(d=_TruncDate("date_joined"))
            .values("d").annotate(n=_Count("id")))
    per = {r["d"]: r["n"] for r in rows}
    series = [{"d": day0 + timedelta(days=i), "n": per.get(day0 + timedelta(days=i), 0)} for i in range(30)]
    peak = max([s["n"] for s in series] + [1])
    for s in series:
        s["pct"] = max(3, round(s["n"] * 100 / peak)) if s["n"] else 2
    k = {
        "users": User.objects.count(),
        "new7": User.objects.filter(date_joined__gte=now - timedelta(days=7)).count(),
        "active24": User.objects.filter(last_login__gte=now - timedelta(hours=24)).count(),
        "active7": User.objects.filter(last_login__gte=now - timedelta(days=7)).count(),
        "blocked": User.objects.filter(is_active=False).count(),
        "signups30": sum(s["n"] for s in series),
        "mail_failed": OutboxEmail.objects.filter(delivered=False, created__gte=now - timedelta(days=7)).count(),
        "mail_total": OutboxEmail.objects.filter(created__gte=now - timedelta(days=7)).count(),
    }
    sites = None
    if _apps.is_installed("jobsites"):
        JobSite = _apps.get_model("jobsites", "JobSite")
        SiteListing = _apps.get_model("jobsites", "SiteListing")
        failing = [s for s in JobSite.objects.exclude(last_status="") if s.last_status.startswith(_FAIL)]
        last = JobSite.objects.aggregate(m=_Max("last_scanned"))["m"]
        sites = {"total": JobSite.objects.count(), "failing": failing[:8], "n_failing": len(failing),
                 "last": last, "new24": SiteListing.objects.filter(found_at__gte=now - timedelta(hours=24)).count(),
                 "listings": SiteListing.objects.count(),
                 "stale": (last is None) or (last < now - timedelta(hours=3))}
    db = _settings.DATABASES["default"]
    db_size = None
    if "sqlite" in db["ENGINE"]:
        try:
            db_size = round(_os.path.getsize(str(db["NAME"])) / 1048576, 1)
        except OSError:
            pass
    checks = [
        ("Debug mode", not _settings.DEBUG, "Off" if not _settings.DEBUG else "On - fine on your PC, must be off before going public"),
        ("Secret key", "insecure" not in _settings.SECRET_KEY and len(_settings.SECRET_KEY) >= 40,
         "Strong" if "insecure" not in _settings.SECRET_KEY and len(_settings.SECRET_KEY) >= 40 else "Weak or default - set DJANGO_SECRET_KEY in .env"),
        ("Email delivery", bool(getattr(_settings, "KN_REAL_EMAIL_BACKEND", "")),
         "Connected" if getattr(_settings, "KN_REAL_EMAIL_BACKEND", "") else "Not connected - resets go to the outbox only"),
        ("Database", "sqlite" not in db["ENGINE"],
         ("PostgreSQL" if "postgres" in db["ENGINE"] else db["ENGINE"].split(".")[-1]) if "sqlite" not in db["ENGINE"]
         else "SQLite%s - switch to PostgreSQL before heavy traffic" % (" (%s MB)" % db_size if db_size is not None else "")),
        ("HTTPS cookies", bool(getattr(_settings, "SESSION_COOKIE_SECURE", False)),
         "On" if getattr(_settings, "SESSION_COOKIE_SECURE", False) else "Off - turn on when the site has HTTPS"),
    ]
    if sites is not None:
        checks.append(("Automatic job checks", not sites["stale"],
                       "Running (last %s ago)" % timesince(sites["last"]) if not sites["stale"]
                       else "Not run in the last 3 hours - check Task Scheduler"))
    return render(request, "staffdesk/overview.html", {
        "k": k, "series": series, "peak": peak, "sites": sites, "checks": checks,
        "recent": User.objects.order_by("-date_joined")[:8],
        "seen": User.objects.filter(last_login__isnull=False).order_by("-last_login")[:8],
    })


from django.utils.timesince import timesince  # noqa: E402

from datetime import timedelta

from django.apps import apps
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .checks import db_ok, health, last_sync
from .models import OpsEvent, OpsSettings

staff_only = user_passes_test(lambda u: u.is_active and u.is_staff, login_url="/admin/login/")
FAIL_WORDS = ("Could not", "refused", "Check failed", "Private", "could not be found", "not a web page", "Too many")


@never_cache
@staff_only
def hub(request):
    U = get_user_model()
    now = timezone.now()
    users = U.objects.all()
    has_sd = apps.is_installed("staffdesk")
    stats = [
        ("Total users", users.count(), "/staff/users/" if has_sd else ""),
        ("Active today", users.filter(last_login__gte=now - timedelta(hours=24)).count(), "/staff/users/?f=online" if has_sd else ""),
        ("Active this week", users.filter(last_login__gte=now - timedelta(days=7)).count(), ""),
        ("New this week", users.filter(date_joined__gte=now - timedelta(days=7)).count(), "/staff/users/?f=new" if has_sd else ""),
        ("Errors (24h)", OpsEvent.objects.filter(kind="error", created__gte=now - timedelta(hours=24)).count(), "#errors"),
        ("Failed sign-ins (24h)", OpsEvent.objects.filter(kind="security", message__startswith="Failed",
                                                          created__gte=now - timedelta(hours=24)).count(), "#security"),
    ]
    if apps.is_installed("jobsites"):
        from jobsites.models import SiteListing
        stats.append(("Openings found today", SiteListing.objects.filter(found_at__gte=now - timedelta(hours=24)).count(), "/job-sites/?tab=sites"))
    if has_sd:
        from staffdesk.models import OutboxEmail
        stats.append(("Emails not delivered", OutboxEmail.objects.filter(delivered=False).count(), "/staff/outbox/"))

    start = (now - timedelta(days=29)).date()
    raw = dict(users.filter(date_joined__date__gte=start).annotate(d=TruncDate("date_joined"))
               .values("d").annotate(n=Count("id")).values_list("d", "n"))
    days = [start + timedelta(days=i) for i in range(30)]
    peak = max([raw.get(d, 0) for d in days] + [1])
    chart = [{"d": d, "n": raw.get(d, 0), "h": max(3, int(raw.get(d, 0) * 100 / peak))} for d in days]

    failing = []
    if apps.is_installed("jobsites"):
        from jobsites.models import JobSite
        q = Q()
        for w in FAIL_WORDS:
            q |= Q(last_status__icontains=w)
        failing = JobSite.objects.filter(q).order_by("name")[:15]

    admin_log = []
    if apps.is_installed("django.contrib.admin"):
        from django.contrib.admin.models import LogEntry
        admin_log = LogEntry.objects.select_related("user", "content_type")[:8]

    return render(request, "kn_ops/hub.html", {
        "s": OpsSettings.get(), "stats": stats, "chart": chart, "health": health(),
        "failing": failing, "admin_log": admin_log,
        "errors": OpsEvent.objects.filter(kind="error")[:10],
        "security": OpsEvent.objects.filter(kind="security")[:10],
        "ops_log": OpsEvent.objects.filter(kind="admin")[:10],
        "newest": users.order_by("-date_joined")[:6],
        "has_staffdesk": has_sd, "has_jobsites": apps.is_installed("jobsites"),
        "levels": OpsSettings.LEVELS,
    })


@staff_only
@require_POST
def maintenance(request):
    s = OpsSettings.objects.get_or_create(pk=1)[0]
    s.maintenance = request.POST.get("on") == "1"
    msg = request.POST.get("message", "").strip()[:300]
    if msg:
        s.maintenance_message = msg
    s.updated_by = request.user.get_username()
    s.save()
    OpsEvent.record("admin", "Maintenance mode turned %s" % ("ON" if s.maintenance else "OFF"), request)
    messages.success(request, "Maintenance mode is now %s." % ("ON - visitors see the maintenance page" if s.maintenance else "OFF"))
    return redirect("kn_ops:hub")


@staff_only
@require_POST
def announce(request):
    s = OpsSettings.objects.get_or_create(pk=1)[0]
    s.announcement = "" if request.POST.get("clear") else request.POST.get("text", "").strip()[:300]
    lvl = request.POST.get("level", "info")
    s.announcement_level = lvl if lvl in dict(OpsSettings.LEVELS) else "info"
    s.updated_by = request.user.get_username()
    s.save()
    OpsEvent.record("admin", "Announcement %s" % ("cleared" if not s.announcement else "set: " + s.announcement[:120]), request)
    messages.success(request, "Announcement %s." % ("removed" if not s.announcement else "published"))
    return redirect("kn_ops:hub")


@staff_only
@require_POST
def clear_errors(request):
    n = OpsEvent.objects.filter(kind="error").delete()[0]
    OpsEvent.record("admin", "Cleared %d error records" % n, request)
    return redirect("kn_ops:hub")


@never_cache
def status(request):
    s = OpsSettings.get()
    ok = db_ok()
    state = "maintenance" if s.maintenance else ("ok" if ok else "down")
    return render(request, "kn_ops/status.html", {"s": s, "db": ok, "sync": last_sync(), "state": state},
                  status=200 if ok else 503)


@never_cache
def healthz(request):
    # Render pings this every few seconds: don't touch the database unless ?deep=1
    ok = db_ok() if request.GET.get("deep") else True
    return JsonResponse({"status": "ok" if ok else "error", "database": ok if request.GET.get("deep") else None,
                         "time": timezone.now().isoformat()}, status=200 if ok else 503)


@login_required
@require_POST
def cv_parse(request):
    from .cvparse import CVError, read_cv
    f = request.FILES.get("cv")
    if not f:
        return JsonResponse({"ok": False, "error": "No file received."}, status=400)
    if f.size > 6 * 1024 * 1024:
        return JsonResponse({"ok": False, "error": "File is larger than 6 MB."}, status=400)
    try:
        data = read_cv(f.read(), f.name)
    except CVError as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=422)
    except Exception as e:
        OpsEvent.record("error", "CV read failed: %s" % e, request)
        return JsonResponse({"ok": False, "error": "Could not read this CV."}, status=500)
    data.pop("text", None)
    return JsonResponse({"ok": True, "fields": data})


# --- KaziNova: admin delete button on job listings ---
import json as _kn_json
import re
from urllib.parse import urlparse as _kn_up

from django.urls import Resolver404 as _KnR404, resolve as _kn_resolve


def _kn_find(href, host):
    """Map a link found on a job card to (kind, pk, title)."""
    from .jobclean import job_models
    p = _kn_up(href)
    ms = {M._meta.label: (M, tf, uf) for M, tf, uf, df, owned in job_models() if not owned}
    if p.netloc and p.netloc != host:  # external advert link
        for label, (M, tf, uf) in ms.items():
            if uf is None:
                continue
            o = M._default_manager.filter(**{uf.name: href}).first() or \
                M._default_manager.filter(**{uf.name: href.rstrip("/")}).first()
            if o:
                return label, o.pk, getattr(o, tf.name)
        return None
    path = p.path or "/"
    if not re.search(r"job|listing|opening|vacanc|role|posting|go", path, re.I) or re.search(r"application|pipeline|studio|library|staff|admin", path, re.I):
        return None
    try:
        m = _kn_resolve(path)
    except _KnR404:
        return None
    key = next((m.kwargs[k] for k in ("pk", "id", "job_id", "job_pk", "listing_id", "slug") if k in m.kwargs), None)
    if key is None:
        return None
    if m.func.__module__.startswith("jobsites") and m.url_name == "go":
        label = "jobsites.SiteListing"
    else:
        label = next((l for l in ms if l != "jobsites.SiteListing"), None)
    if label not in ms:
        return None
    M, tf, uf = ms[label]
    f = "slug" if (isinstance(key, str) and not key.isdigit() and any(x.name == "slug" for x in M._meta.fields)) else "pk"
    o = M._default_manager.filter(**{f: key}).first()
    return (label, o.pk, getattr(o, tf.name)) if o else None


@staff_only
@require_POST
def job_lookup(request):
    try:
        cards = _kn_json.loads(request.body or b"{}").get("cards", [])[:300]
    except ValueError:
        return JsonResponse({"ok": False}, status=400)
    host, out, seen = request.get_host(), [], set()
    for i, hrefs in enumerate(cards):
        for h in (hrefs or [])[:12]:
            try:
                r = _kn_find(str(h), host)
            except Exception:
                r = None
            if r:
                out.append({"i": i, "kind": r[0], "id": r[1], "title": str(r[2])[:160]})
                break
    return JsonResponse({"ok": True, "jobs": out})


@staff_only
@require_POST
def job_delete(request):
    from django.apps import apps as _a
    from .jobclean import job_models
    kind, pk = request.POST.get("kind", ""), request.POST.get("id", "")
    allowed = {M._meta.label: (M, uf) for M, tf, uf, df, owned in job_models() if not owned}
    if kind not in allowed or not pk:
        return JsonResponse({"ok": False, "error": "Unknown job."}, status=400)
    M, uf = allowed[kind]
    o = M._default_manager.filter(pk=pk).first()
    if not o:
        return JsonResponse({"ok": True, "gone": True})
    title, url = str(o), getattr(o, uf.name) if uf else ""
    o.delete()
    if url:  # remove the twin copy (site listing <-> main job list)
        for label, (M2, uf2) in allowed.items():
            if M2 is not M and uf2 is not None:
                M2._default_manager.filter(**{uf2.name: url}).delete()
    OpsEvent.record("admin", "Deleted job: %s" % title[:150], request)
    return JsonResponse({"ok": True})

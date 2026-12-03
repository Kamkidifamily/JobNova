from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver

from .models import OpsEvent


@receiver(user_logged_in)
def _staff_login(sender, request, user, **kw):
    if user.is_staff:
        OpsEvent.record("security", "Admin signed in: %s" % user.get_username(), request, user=user.get_username())


@receiver(user_login_failed)
def _failed(sender, credentials, request=None, **kw):
    who = credentials.get("username") or credentials.get("email") or credentials.get("login") or "?"
    OpsEvent.record("security", "Failed sign-in for '%s'" % str(who)[:80], request, user="")


# --- KaziNova: CV reader endpoint used by cvfill.js ---
from django.contrib.auth.decorators import login_required as _kn_login
from django.views.decorators.http import require_POST as _kn_post


@_kn_login
@_kn_post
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

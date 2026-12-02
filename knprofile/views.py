import json

from django.apps import apps
from django.contrib import messages
from django.contrib.auth import get_user_model, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm
from django.core import serializers
from django.core.serializers.json import DjangoJSONEncoder
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AccountForm, DeleteForm, ProfileForm
from .models import UserProfile

User = get_user_model()
SKIP = {"sessions.session", "admin.logentry", "socialaccount.socialtoken", "account.emailconfirmation",
        "staffdesk.outboxemail", "authtoken.token", "knprofile.userprofile", "auth.user_groups",
        "auth.user_user_permissions"}


def _owned(user):
    """Yield (model, queryset) for every model that belongs to this user."""
    for model in apps.get_models():
        label = model._meta.label_lower
        if label in SKIP or model is User:
            continue
        for f in model._meta.concrete_fields:
            if f.is_relation and f.related_model is User:
                yield model, model._default_manager.filter(**{f.name: user})
                break


def _url(name):
    try:
        return reverse(name)
    except NoReverseMatch:
        return ""


def _providers(user):
    if not apps.is_installed("allauth.socialaccount"):
        return []
    return sorted({a.provider.replace("_oauth2", "").title() for a in user.socialaccount_set.all()})


@login_required
def me(request):
    u = request.user
    profile, _ = UserProfile.objects.get_or_create(user=u)
    af = AccountForm(request.POST or None, instance=u, prefix="a")
    pf = ProfileForm(request.POST or None, instance=profile, prefix="p")
    if request.method == "POST":
        if af.is_valid() and pf.is_valid():
            af.save()
            pf.save()
            messages.success(request, "Your details were saved.")
            return redirect(reverse("knprofile:me") + "#details")
        messages.error(request, "Please fix the highlighted fields.")
    pw_form = (PasswordChangeForm if u.has_usable_password() else SetPasswordForm)(u)
    data = []
    for model, qs in _owned(u):
        n = qs.count()
        if n:
            data.append({"name": str(model._meta.verbose_name_plural).capitalize(), "n": n})
    data.sort(key=lambda d: -d["n"])
    return render(request, "knprofile/me.html", {
        "af": af, "pf": pf, "pw_form": pw_form, "del_form": DeleteForm(user=u),
        "profile": profile, "providers": _providers(u), "data": data,
        "has_password": u.has_usable_password(),
        "email_url": _url("account_email"), "connections_url": _url("socialaccount_connections"),
    })


@login_required
@require_POST
def password(request):
    u = request.user
    form = (PasswordChangeForm if u.has_usable_password() else SetPasswordForm)(u, request.POST)
    if form.is_valid():
        form.save()
        update_session_auth_hash(request, form.user)
        messages.success(request, "Password updated.")
    else:
        messages.error(request, " ".join(str(e) for errs in form.errors.values() for e in errs))
    return redirect(reverse("knprofile:me") + "#security")


@login_required
def export(request):
    u = request.user
    out = {
        "exported_at": timezone.now(),
        "account": {"username": u.get_username(), "first_name": u.first_name, "last_name": u.last_name,
                    "email": u.email, "date_joined": u.date_joined, "last_login": u.last_login,
                    "sign_in_methods": (["Password"] if u.has_usable_password() else []) + _providers(u)},
        "profile": {},
        "records": {},
    }
    p = UserProfile.objects.filter(user=u).first()
    if p:
        out["profile"] = {"headline": p.headline, "phone": p.phone, "location": p.location, "bio": p.bio}
    for model, qs in _owned(u):
        try:
            rows = json.loads(serializers.serialize("json", qs[:5000]))
        except Exception:
            continue
        if rows:
            out["records"][model._meta.label_lower] = [dict(r["fields"], id=r["pk"]) for r in rows]
    resp = HttpResponse(json.dumps(out, cls=DjangoJSONEncoder, indent=2), content_type="application/json")
    resp["Content-Disposition"] = 'attachment; filename="kazinova-my-data-%s.json"' % timezone.now().strftime("%Y%m%d")
    return resp


@login_required
@require_POST
def delete(request):
    u = request.user
    if u.is_superuser:
        messages.error(request, "The site owner account cannot be deleted from here.")
        return redirect(reverse("knprofile:me") + "#danger")
    form = DeleteForm(request.POST, user=u)
    if not form.is_valid():
        messages.error(request, " ".join(form.non_field_errors()) or "Could not delete the account.")
        return redirect(reverse("knprofile:me") + "#danger")
    logout(request)
    u.delete()
    return redirect("/")


def whoami(request):
    u = request.user
    if not u.is_authenticated:
        return JsonResponse({"auth": False})
    name = u.get_full_name() or u.get_username()
    return JsonResponse({"auth": True, "staff": u.is_staff, "name": name, "initial": name[:1].upper()})
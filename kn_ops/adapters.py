"""KaziNova account adapter: no more error 500 when a sign-up hits an existing username/email
(usually a double-click on 'Create account' while the free server is waking up)."""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.shortcuts import redirect
from django.utils.module_loading import import_string

try:
    from allauth.core.exceptions import ImmediateHttpResponse
except ImportError:  # older django-allauth
    from allauth.exceptions import ImmediateHttpResponse

_base_path = getattr(settings, "KN_BASE_ACCOUNT_ADAPTER", "") or "allauth.account.adapter.DefaultAccountAdapter"
if _base_path.endswith("KnAccountAdapter"):
    _base_path = "allauth.account.adapter.DefaultAccountAdapter"
_Base = import_string(_base_path)


class KnAccountAdapter(_Base):
    def save_user(self, request, user, form, commit=True):
        if not commit:
            return super().save_user(request, user, form, commit=False)
        try:
            with transaction.atomic():
                return super().save_user(request, user, form, commit=True)
        except IntegrityError:
            U = get_user_model()
            uname = getattr(user, U.USERNAME_FIELD, "") or ""
            existing = U.objects.filter(**{U.USERNAME_FIELD + "__iexact": uname}).first() if uname else None
            if existing is None and getattr(user, "email", ""):
                existing = U.objects.filter(email__iexact=user.email).first()
            pw = (getattr(form, "cleaned_data", {}) or {}).get("password1")
            if existing is not None and pw and existing.check_password(pw):
                messages.success(request, "Your account is ready. Sign in to continue.")
                raise ImmediateHttpResponse(redirect("account_login"))
            messages.error(request, "That username or email is already registered. Sign in, or choose a different one.")
            raise ImmediateHttpResponse(redirect("account_signup"))
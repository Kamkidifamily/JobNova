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
from . import bridge  # noqa: E402,F401  (link jobs -> main job list)
from . import cvprofile  # noqa: E402,F401  (CV upload -> Career profile)
from . import jobclean  # noqa: E402,F401  (link filter + expired jobs)

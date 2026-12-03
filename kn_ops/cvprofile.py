"""KaziNova: when a CV (PDF/.docx) is uploaded anywhere - e.g. CV templates - read it on the server
and fill the EMPTY fields of the user's Career profile. Nothing the user typed is overwritten."""
import logging
import re

from django.apps import apps
from django.conf import settings
from django.db import models, transaction
from django.db.models.signals import post_save

log = logging.getLogger(__name__)
SKIP = {"auth", "admin", "contenttypes", "sessions", "sites", "account", "socialaccount", "mfa",
        "usersessions", "kn_ops", "staffdesk", "jobsites"}
RULES = [  # (field-name regex, parsed key)
    (r"^(full_?name|name|display_?name|candidate_?name)$", "full_name"),
    (r"^first_?name$", "first_name"),
    (r"^(last_?name|surname)$", "last_name"),
    (r"^(headline|title|job_?title|current_?(role|title|position)|profession)$", "headline"),
    (r"^(email|e_?mail|contact_?email)$", "email"),
    (r"^(phone|phone_?number|mobile|telephone|tel)$", "phone"),
    (r"^(location|city|address|town)$", "location"),
    (r"linkedin", "linkedin"),
    (r"github", "github"),
    (r"^(portfolio|website|portfolio_?url|website_?url|personal_?url)$", "website"),
    (r"^(summary|professional_?summary|profile_?summary|about|bio|objective)$", "summary"),
    (r"^(skills|key_?skills|core_?skills|skill_?list)$", "skills"),
    (r"^(experience|work_?experience|employment(_?history)?)$", "experience"),
    (r"^(education|qualifications)$", "education"),
    (r"^(certifications?|certificates|licen[cs]es)$", "certifications"),
    (r"^languages?$", "languages"),
    (r"^(achievements?|awards?)$", "achievements"),
    (r"^(referees?|references?)$", "referees"),
    (r"^(years_?(of_?)?experience|experience_?years)$", "years_experience"),
]
TEXT = (models.CharField, models.TextField)


def _key(field):
    for rx, key in RULES:
        if re.search(rx, field.name, re.I):
            return key
    return None


def _user_model():
    return apps.get_model(settings.AUTH_USER_MODEL)


def profile_model():
    """The one-to-one 'Career profile' model with the most matching field names."""
    U, best, score = _user_model(), None, 2
    for m in apps.get_models():
        if m._meta.app_label in SKIP or m._meta.abstract:
            continue
        link = next((f for f in m._meta.concrete_fields
                     if isinstance(f, models.OneToOneField) and f.related_model is U), None)
        if not link:
            continue
        s = sum(1 for f in m._meta.concrete_fields if _key(f))
        if s > score:
            best, score = (m, link), s
    return best


def _phone(v):
    d = re.sub(r"[^\d+]", "", v)
    if d.startswith("0") and len(d) == 10:
        return "+254" + d[1:]
    if d.startswith("254"):
        return "+" + d
    return d or v


def fill_profile(user, data):
    found = profile_model()
    if not found:
        log.warning("CV fill: no Career profile model found")
        return []
    M, link = found
    prof = M._default_manager.filter(**{link.name: user}).first()
    if prof is None:
        try:
            prof = M._default_manager.create(**{link.name: user})
        except Exception as e:
            log.warning("CV fill: cannot create profile: %s", e)
            return []
    changed = []
    for f in M._meta.concrete_fields:
        key = _key(f)
        if not key or f is link or f.primary_key:
            continue
        val = data.get(key)
        if key == "full_name" and not val and data.get("first_name"):
            val = (data["first_name"] + " " + data.get("last_name", "")).strip()
        if val in (None, "", []):
            continue
        cur = getattr(prof, f.attname)
        if cur not in (None, "", [], 0):
            continue  # never overwrite what the user typed
        if isinstance(f, models.JSONField):
            val = data.get("skills_list") if key == "skills" else val
        elif isinstance(f, (models.IntegerField, models.FloatField, models.DecimalField)):
            if not isinstance(val, (int, float)):
                continue
        elif isinstance(f, TEXT):
            if key == "phone":
                val = _phone(str(val))
            val = str(val)
            if isinstance(f, models.CharField) or not isinstance(f, models.TextField):
                val = val.split("\n")[0] if key not in ("skills",) else val.replace("\n", ", ")
            if f.max_length:
                val = val[: f.max_length]
            if isinstance(f, models.URLField) and not val.startswith("http"):
                val = "https://" + val
        else:
            continue
        setattr(prof, f.attname, val)
        changed.append(f.name)
    if changed:
        prof.save(update_fields=changed + [f.name for f in M._meta.concrete_fields if getattr(f, "auto_now", False)])
    return changed


def _cv_file(instance):
    for f in instance._meta.concrete_fields:
        if isinstance(f, models.FileField):
            v = getattr(instance, f.name)
            if v and str(v.name).lower().endswith((".pdf", ".docx")):
                return v
    return None


def _owner(instance):
    U = _user_model()
    for f in instance._meta.concrete_fields:
        if isinstance(f, models.ForeignKey) and f.related_model is U:
            return getattr(instance, f.name)
    return None


def _on_save(sender, instance, created, **kw):
    if kw.get("raw"):
        return
    fobj = _cv_file(instance)
    user = _owner(instance) if fobj else None
    if not user:
        return

    def run():
        try:
            from .cvparse import read_cv
            fobj.open("rb")
            try:
                data = read_cv(fobj.read(), fobj.name)
            finally:
                fobj.close()
            done = fill_profile(user, data)
            log.info("CV fill for %s: %s", user, ", ".join(done) or "nothing empty to fill")
        except Exception as e:
            log.warning("CV fill failed for %s: %s", user, e)
            try:
                from .models import OpsEvent
                OpsEvent.record("error", "CV fill failed: %s" % e, user=str(user))
            except Exception:
                pass
    transaction.on_commit(run)


def connect():
    for m in apps.get_models():
        if m._meta.app_label in SKIP:
            continue
        if any(isinstance(f, models.FileField) for f in m._meta.concrete_fields) and \
           any(isinstance(f, models.ForeignKey) and f.related_model is _user_model() for f in m._meta.concrete_fields):
            post_save.connect(_on_save, sender=m, dispatch_uid="kn_cvfill_%s" % m._meta.label_lower)


connect()

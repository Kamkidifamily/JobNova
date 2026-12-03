"""KaziNova job hygiene:
 - removes 'listings' that are really navigation links (Apply now, Jobs in Nairobi, www.site.com, category pages...)
 - removes jobs whose deadline has passed (jobs saved in someone's pipeline are hidden instead of deleted)
Runs on deploy, from the GitHub job-sync workflow, and at most once an hour in the background."""
import logging
import re
import threading
from datetime import datetime, time
from urllib.parse import parse_qs, urlparse

from django.apps import apps
from django.core.cache import cache
from django.core.signals import request_finished
from django.db import models
from django.db.models.signals import post_save
from django.utils import timezone

log = logging.getLogger(__name__)

URLISH = re.compile(r"^(https?://|www\.)|^[\w.-]+\.(com|co\.ke|ke|org|net|io|info|africa|co)(/\S*)?$", re.I)
GENERIC = re.compile(
    r"^(apply( now| here| online)?|view( job| jobs| details| all| more)?|read more|more( details| info)?|details|"
    r"click here|see (all|more)|log ?in|sign ?(in|up)|register|home|next|prev(ious)?|back|jobs?|careers?|vacanc(y|ies)|"
    r"all jobs|browse( all)? jobs|latest jobs|search( jobs)?|job alerts?|post a job|employers?|contact( us)?|about( us)?|"
    r"privacy|terms|faq|help|subscribe|share|download|learn more|find out more)\W*$", re.I)
PAGEISH = re.compile(r"^(jobs?|vacancies|careers?|opportunities)\s+(in|at|by|for|from)\b|\b(jobs|vacancies)\s*(in \w+)?\s*$|\(\d+\)\s*$|^\d+\s+(jobs|vacancies)", re.I)
BAD_PATH = re.compile(r"/(category|categories|tag|tags|page|search|location|locations|industry|industries|employers?|companies|company-list|"
                      r"login|signin|register|signup|about|contact|privacy|terms|faq|blog|news)(/|$)", re.I)
DEADLINE_NAMES = ["deadline", "closing_date", "close_date", "closes_at", "closes_on", "expires_at", "expiry_date",
                  "expiration_date", "application_deadline", "apply_by", "due_date", "valid_through", "end_date"]
ACTIVE_NAMES = ["is_active", "active", "is_open", "open", "published", "is_published", "visible"]
SKIP = {"auth", "admin", "contenttypes", "sessions", "sites", "account", "socialaccount", "mfa", "usersessions",
        "kn_ops", "staffdesk"}


def is_junk(title, url=""):
    t = " ".join((title or "").split())
    if len(re.findall(r"[A-Za-z]", t)) < 4:
        return True
    if URLISH.search(t) or GENERIC.match(t) or PAGEISH.search(t):
        return True
    if url:
        p = urlparse(url)
        segs = [s for s in p.path.split("/") if s]
        q = parse_qs(p.query)
        if BAD_PATH.search(p.path) or "page" in q or "q" in q or "search" in q:
            return True
        if not segs and not p.query:
            return True  # a site's home page, not a job
    return False


def _field(M, names, types):
    by = {f.name: f for f in M._meta.concrete_fields}
    for n in names:
        f = by.get(n)
        if f is not None and isinstance(f, types):
            return f
    return None


def job_models():
    """[(model, title_field, url_field_or_None, deadline_field_or_None, user_owned)]"""
    out = []
    try:
        from .bridge import job_model
        M = job_model()
    except Exception:
        M = None
    cands = [M] if M else []
    for label in ("jobsites.SiteListing", "jobsites.JobLink"):
        try:
            cands.append(apps.get_model(label))
        except LookupError:
            pass
    for M in cands:
        t = _field(M, ["title", "job_title", "name", "role"], (models.CharField, models.TextField))
        u = _field(M, ["url", "apply_url", "source_url", "job_url", "link", "external_url", "listing_url", "application_url"],
                   (models.URLField, models.CharField, models.TextField))
        d = _field(M, DEADLINE_NAMES, (models.DateField, models.DateTimeField))
        owned = M._meta.label == "jobsites.JobLink"
        if t:
            out.append((M, t, u, d, owned))
    return out


def _referenced(obj):
    for rel in obj._meta.related_objects:
        if not rel.auto_created or rel.related_model._meta.app_label in SKIP:
            continue
        try:
            if rel.one_to_many or rel.many_to_many:
                if getattr(obj, rel.get_accessor_name()).exists():
                    return True
            elif rel.one_to_one:
                if rel.related_model._default_manager.filter(**{rel.field.name: obj}).exists():
                    return True
        except Exception:
            return True
    return False


def clean(dry=False):
    report = {"junk": 0, "expired_deleted": 0, "expired_hidden": 0, "kept_in_pipelines": 0}
    today = timezone.localdate()
    from django.conf import settings
    start = datetime.combine(today, time.min)
    if settings.USE_TZ:
        start = timezone.make_aware(start)
    for M, tf, uf, df, owned in job_models():
        qs = M._default_manager.all()
        # 1. navigation links that slipped in as "jobs" (never touch a user's own pasted links)
        if not owned:
            ids = [o.pk for o in qs.only("pk", tf.name, *( [uf.name] if uf else [])).iterator()
                   if is_junk(getattr(o, tf.name), getattr(o, uf.name) if uf else "")]
            report["junk"] += len(ids)
            if ids and not dry:
                for i in range(0, len(ids), 500):
                    M._default_manager.filter(pk__in=ids[i:i + 500]).delete()
        # 2. deadline passed
        if df is None:
            continue
        cut = start if isinstance(df, models.DateTimeField) else today
        expired = M._default_manager.filter(**{df.name + "__lt": cut})
        act = _field(M, ACTIVE_NAMES, (models.BooleanField,))
        for o in expired.iterator():
            if not owned and _referenced(o):
                report["kept_in_pipelines"] += 1
                if act is not None and getattr(o, act.name):
                    report["expired_hidden"] += 1
                    if not dry:
                        M._default_manager.filter(pk=o.pk).update(**{act.name: False})
                continue
            report["expired_deleted"] += 1
            if not dry:
                o.delete()
    return report


# --- run automatically ---------------------------------------------------------------
def _bg():
    from django.db import connection
    try:
        r = clean()
        if any(r.values()):
            log.info("Job clean-up: %s", r)
    except Exception as e:
        log.warning("Job clean-up failed: %s", e)
    finally:
        connection.close()


def _maybe_run(sender, **kw):
    try:
        if cache.add("kn_jobclean_lock", 1, 3600):
            threading.Thread(target=_bg, daemon=True).start()
    except Exception:
        pass


request_finished.connect(_maybe_run, dispatch_uid="kn_jobclean_hourly")


def _on_listing(sender, instance, created, **kw):
    if created and is_junk(instance.title, instance.url):
        instance.delete()


post_save.connect(_on_listing, sender="jobsites.SiteListing", dispatch_uid="kn_jobclean_listing")

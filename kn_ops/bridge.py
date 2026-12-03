"""KaziNova: copy openings found on saved job sites (jobsites.SiteListing) into the main
job list that Overview / Discover jobs shows. Auto-detects the job model; override with
KN_JOB_MODEL = "app_label.ModelName" in settings."""
import hashlib
import logging

from django.apps import apps
from django.conf import settings
from django.db import models, transaction
from django.utils.text import slugify

log = logging.getLogger(__name__)
SKIP = {"jobsites", "kn_ops", "staffdesk", "auth", "admin", "contenttypes", "sessions", "sites",
        "account", "socialaccount", "mfa", "usersessions"}
URL_NAMES = ["apply_url", "url", "source_url", "job_url", "link", "external_url", "listing_url", "application_url"]
TITLE_NAMES = ["title", "job_title", "name", "role"]
COMPANY_NAMES = ["company", "company_name", "employer", "organization", "organisation", "org"]
SOURCE_NAMES = ["source", "source_name", "board", "site", "provider", "origin"]
POSTED_NAMES = ["posted_at", "posted_on", "date_posted", "published_at", "published", "posted", "created_at_source"]
DESC_NAMES = ["description", "summary", "details", "body"]
ID_NAMES = ["external_id", "source_id", "guid", "remote_id", "job_id"]
ACTIVE_NAMES = ["is_active", "active", "is_open", "open"]


def _field(model, names, types=None):
    by = {f.name: f for f in model._meta.concrete_fields}
    for n in names:
        f = by.get(n)
        if f is not None and (types is None or isinstance(f, types)):
            return f
    return None


def job_model():
    path = getattr(settings, "KN_JOB_MODEL", "")
    if path:
        return apps.get_model(path)
    best, score = None, -1
    for m in apps.get_models():
        meta = m._meta
        if meta.app_label in SKIP or meta.abstract or meta.proxy:
            continue
        t = _field(m, TITLE_NAMES, (models.CharField, models.TextField))
        u = _field(m, URL_NAMES, (models.URLField, models.CharField, models.TextField))
        if not (t and u):
            continue
        s = 0
        s += 5 if m.__name__.lower() in ("job", "jobposting", "joblisting", "opportunity", "vacancy", "posting") else 0
        s += 3 if meta.app_label in ("jobs", "core", "tracker", "discover") else 0
        s += 2 if _field(m, COMPANY_NAMES) else 0
        s += 1 if _field(m, POSTED_NAMES) else 0
        s -= 6 if any(isinstance(f, models.ForeignKey) and f.related_model is apps.get_model(settings.AUTH_USER_MODEL)
                      and not f.null for f in meta.concrete_fields) else 0
        if s > score:
            best, score = m, s
    return best


def _value_for(f, listing):
    if f.choices:
        return f.default if f.has_default() else f.choices[0][0]
    if isinstance(f, models.DateTimeField):
        return listing.found_at
    if isinstance(f, models.DateField):
        return listing.found_at.date()
    if isinstance(f, (models.BooleanField,)):
        return False
    if isinstance(f, (models.IntegerField, models.FloatField, models.DecimalField)):
        return 0
    if isinstance(f, (models.CharField, models.TextField)):
        return ""
    return None


def upsert(listing, M=None):
    from .jobclean import is_junk
    if is_junk(listing.title, listing.url):
        return None
    M = M or job_model()
    if M is None:
        return None
    site = listing.site
    title_f = _field(M, TITLE_NAMES, (models.CharField, models.TextField))
    url_f = _field(M, URL_NAMES, (models.URLField, models.CharField, models.TextField))
    data = {title_f.name: listing.title[: title_f.max_length or 10000]}
    for names, val in ((COMPANY_NAMES, site.name), (SOURCE_NAMES, site.name)):
        f = _field(M, names, (models.CharField, models.TextField))
        if f is not None and f.name not in data:
            if f.choices:
                keys = [str(c[0]) for c in f.choices]
                pick = next((k for k in keys if k.lower() in ("site", "sites", "link", "links", "manual", "scraped", "board", "other")), None)
                if pick is not None:
                    data[f.name] = pick
                continue
            data[f.name] = (val or "")[: f.max_length or 10000]
    f = _field(M, ["location", "city", "place"], (models.CharField,))
    if f is not None and not f.choices:
        data[f.name] = "See listing"
    f = _field(M, POSTED_NAMES, (models.DateTimeField, models.DateField))
    if f is not None:
        data[f.name] = listing.found_at if isinstance(f, models.DateTimeField) else listing.found_at.date()
    f = _field(M, DESC_NAMES, (models.CharField, models.TextField))
    if f is not None:
        data[f.name] = ("Opening found on %s. Open the listing for full details and how to apply." % site.name)[: f.max_length or 10000]
    f = _field(M, ID_NAMES, (models.CharField,))
    if f is not None:
        data[f.name] = ("site-%s" % listing.pk)[: f.max_length]
    f = _field(M, ACTIVE_NAMES, (models.BooleanField,))
    if f is not None:
        data[f.name] = True
    existing = M._default_manager.filter(**{url_f.name: listing.url}).first()
    try:
        with transaction.atomic():
            if existing:
                for k in (title_f.name,):
                    setattr(existing, k, data[k])
                existing.save()
                return existing
            for fld in M._meta.concrete_fields:
                if fld.primary_key or fld.auto_created or fld.name in data or fld.name == url_f.name:
                    continue
                if getattr(fld, "auto_now", False) or getattr(fld, "auto_now_add", False):
                    continue
                if isinstance(fld, models.SlugField):
                    h = hashlib.md5(listing.url.encode()).hexdigest()[:6]
                    data[fld.name] = (slugify(listing.title)[: (fld.max_length or 50) - 7] + "-" + h)
                    continue
                if fld.null or fld.has_default():
                    continue
                if isinstance(fld, models.ForeignKey):
                    raise ValueError("%s.%s is a required link to another table" % (M.__name__, fld.name))
                data[fld.name] = _value_for(fld, listing)
            data[url_f.name] = listing.url[: url_f.max_length or 10000]
            return M._default_manager.create(**data)
    except Exception as e:
        log.warning("Could not add '%s' to %s: %s", listing.title, M.__name__, e)
        return None


def bridge_all():
    M = job_model()
    if M is None:
        return None, 0, 0
    SiteListing = apps.get_model("jobsites", "SiteListing")
    ok = bad = 0
    for l in SiteListing.objects.select_related("site").iterator():
        if upsert(l, M) is not None:
            ok += 1
        else:
            bad += 1
    return M, ok, bad


# keep the main job list in step whenever a new opening is found
from django.db.models.signals import post_save  # noqa: E402


def _on_listing(sender, instance, created, **kw):
    if created:
        try:
            upsert(instance)
        except Exception as e:
            log.warning("bridge failed: %s", e)


post_save.connect(_on_listing, sender="jobsites.SiteListing", dispatch_uid="kn_bridge_listing")
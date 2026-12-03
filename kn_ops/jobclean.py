"""KaziNova job hygiene:
 - removes 'listings' that are really navigation links (Apply now, Jobs in Nairobi, www.site.com, category pages...)
 - removes jobs whose deadline has passed (jobs saved in someone's pipeline are hidden instead of deleted)
Runs on deploy, from the GitHub job-sync workflow, and at most once an hour in the background."""
import logging
import re
import threading
from datetime import datetime, time, timedelta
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
POSTED_NAMES = ["posted_at", "posted_on", "posted_date", "created_at", "created_on",
                "created", "date_posted", "discovered_at", "found_at"]
MAX_AGE_DAYS = 28
SKIP = {"auth", "admin", "contenttypes", "sessions", "sites", "account", "socialaccount", "mfa", "usersessions",
        "kn_ops", "staffdesk"}


ROLE = re.compile(
    r"\b(officer|manager|engineer|developer|programmer|analyst|assistant|associate|intern(ship)?|consultant|specialist|coordinator|"
    r"accountant|auditor|driver|nurse|doctor|clinician|pharmacist|teacher|tutor|lecturer|trainer|technician|director|head|lead|chief|"
    r"executive|clerk|administrator|admin|supervisor|advisor|adviser|designer|architect|scientist|researcher|writer|editor|"
    r"cashier|sales|marketer|marketing|representative|rep|agent|attendant|operator|mechanic|electrician|plumber|chef|cook|waiter|"
    r"receptionist|secretary|planner|strategist|economist|lawyer|advocate|paralegal|counsel|surveyor|inspector|controller|"
    r"buyer|procurement|logistics|storekeeper|guard|cleaner|caregiver|therapist|psychologist|counsellor|counselor|"
    r"volunteer|fellow|fellowship|graduate trainee|trainee|apprentice|attachment|tester|qa|devops|sre|support|"
    r"partner|principal|president|vp|cto|ceo|cfo|coo|hr|recruiter|banker|teller|underwriter|actuary|statistician|"
    r"photographer|videographer|journalist|reporter|producer|animator|artist|translator|interpreter|pilot|"
    r"farm|agronomist|veterinar\w*|midwife|medical|clinical|laboratory|lab|mentor|facilitator|instructor|"
    r"position|vacancy|role|job opening)\b", re.I)
INFO = re.compile(
    r"\b(application process|how to apply|apply process|hiring process|recruitment process|interview (process|tips)|"
    r"benefits|perks|culture|our (values|story|people|teams?|offices?|locations?)|life at|working at|why (join|work)|"
    r"join (us|our team)|work (with|for) us|meet (the|our) team|students?( and graduates)?|graduates?( programmes?)?|"
    r"early careers?|career (areas|paths?|tips|advice|fair|events?|resources|guide)|diversity|inclusion|equal opportunit|"
    r"faqs?|frequently asked|talent (community|network|pool)|job alerts?|saved jobs|my applications|candidate (portal|home|login)|"
    r"privacy|cookie|terms|accessibility|sitemap|press|investors?|newsroom|events|webinars?|blog|news|stories)\b", re.I)
TAIL = re.compile(r"\b(careers?|jobs|vacancies|opportunities|recruitment|hiring)\s*$", re.I)
JOB_PATH = re.compile(
    r"/(jobs?|vacanc(y|ies)|positions?|openings?|postings?|listings?|requisitions?|roles?|opportunit(y|ies)|careers?/job|job-details?|jobdetails?)"
    r"/[^/?#]*(\d|-[a-z0-9]+-)[^/?#]*", re.I)
JOB_QUERY = ("job_id", "jobid", "job", "id", "req", "reqid", "requisitionid", "filters[job_id]", "gh_jid", "lever-source", "vacancyid")


def looks_like_job_url(url):
    p = urlparse(url or "")
    if JOB_PATH.search(p.path):
        return True
    q = {k.lower() for k in parse_qs(p.query)}
    return any(k in q for k in JOB_QUERY)


def is_junk(title, url=""):
    """True for anything that is not an individual job advert (navigation, info pages, category pages...)."""
    t = " ".join((title or "").split())
    if len(re.findall(r"[A-Za-z]", t)) < 4 or len(t) > 160:
        return True
    if URLISH.search(t) or GENERIC.match(t) or PAGEISH.search(t) or INFO.search(t):
        return True
    p = urlparse(url or "")
    if url:
        q = parse_qs(p.query)
        if BAD_PATH.search(p.path) or "page" in q or "q" in q or "search" in q or INFO.search(p.path.replace("-", " ").replace("_", " ")):
            return True
        if not [s for s in p.path.split("/") if s] and not p.query:
            return True
    if TAIL.search(t) and not ROLE.search(TAIL.sub("", t)):
        return True  # "IBM Careers", "Finance jobs"
    # must positively look like a job: a role word in the title, or a job-detail link
    return not (ROLE.search(t) or looks_like_job_url(url))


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
            ids = [o.pk for o in qs.only("pk", tf.name, *([uf.name] if uf else [])).iterator()
                   if is_junk(getattr(o, tf.name), getattr(o, uf.name) if uf else "")]
            report["junk"] += len(ids)
            if ids and not dry:
                for i in range(0, len(ids), 500):
                    M._default_manager.filter(pk__in=ids[i:i + 500]).delete()

        # 2. deadline passed OR job older than MAX_AGE_DAYS
        conds = models.Q()
        if df is not None:
            cut = start if isinstance(df, models.DateTimeField) else today
            conds |= models.Q(**{df.name + "__lt": cut})
        posted_field = _field(M, POSTED_NAMES, (models.DateField, models.DateTimeField))
        if posted_field is not None:
            age_cutoff = today - timedelta(days=MAX_AGE_DAYS)
            lookup = "__date__lt" if isinstance(posted_field, models.DateTimeField) else "__lt"
            conds |= models.Q(**{posted_field.name + lookup: age_cutoff})
        if not conds:
            continue  # model has neither a deadline nor a posted date, nothing to expire
        expired = M._default_manager.filter(conds)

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

"""KaziNova job hygiene (runs on deploy and from the GitHub job-sync workflow):
 - removes 'listings' that are really navigation links (Apply now, Jobs in Nairobi, category pages...)
 - removes jobs whose deadline has passed
 - removes jobs older than 28 days
 Jobs saved in someone's pipeline are hidden instead of deleted."""
import logging
import re
from datetime import datetime, time, timedelta
from urllib.parse import parse_qs, urlparse

from django.apps import apps
from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.utils import timezone

log = logging.getLogger(__name__)

MAX_AGE_DAYS = 28
URLISH = re.compile(r"^(https?://|www\.)|^[\w.-]+\.(com|co\.ke|ke|org|net|io|info|africa|co)(/\S*)?$", re.I)
GENERIC = re.compile(
    r"^(apply( now| here| online)?|view( job| jobs| details| all| more)?|read more|more( details| info)?|details|"
    r"click here|see (all|more)|log ?in|sign ?(in|up)|register|home|next|prev(ious)?|back|jobs?|careers?|vacanc(y|ies)|"
    r"all jobs|browse( all)? jobs|latest jobs|search( jobs)?|job alerts?|post a job|employers?|contact( us)?|about( us)?|"
    r"privacy|terms|faq|help|subscribe|share|download|learn more|find out more|view company profile|company profile|"
    r"post a job\b.*|job widget|ai job search|online courses.*|free .*resume review|.*resume review)\W*$", re.I)
PAGEISH = re.compile(r"^(jobs?|vacancies|careers?|opportunities)\s+(in|at|by|for|from|online)\b|\bjobs (in|online)\b|\[\d+\]\s*$|\b(jobs|vacancies)\s*(in \w+)?\s*$|\(\d+\)\s*$|^\d+\s+(jobs|vacancies)", re.I)
BAD_PATH = re.compile(r"/(job-category|job-categories|listing_ads|career-services|job-seekers|widget|category|categories|tag|tags|page|search|location|locations|industry|industries|employers?|companies|company-list|"
                      r"login|signin|register|signup|about|contact|privacy|terms|faq|blog|news)(/|$)", re.I)
DEADLINE_NAMES = ["deadline", "closing_date", "close_date", "closes_at", "closes_on", "expires_at", "expiry_date",
                  "expiration_date", "application_deadline", "apply_by", "due_date", "valid_through", "end_date"]
POSTED_NAMES = ["posted_at", "posted_on", "posted_date", "date_posted", "found_at", "created_at", "created_on", "created"]
ACTIVE_NAMES = ["is_active", "active", "is_open", "open", "published", "is_published", "visible"]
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
    r"position|vacancy|role|job opening|leader|engineering)(s|es)?\b", re.I)
INFO = re.compile(
    r"\b(application process|how to apply|apply process|hiring process|recruitment process|interview (process|tips)|"
    r"benefits|perks|culture|our (values|story|people|teams?|offices?|locations?)|life at|working at|why (join|work)|"
    r"join (us|our team)|work (with|for) us|meet (the|our) team|students?( and graduates)?|graduates?( programmes?)?|"
    r"early careers?|career (areas|paths?|tips|advice|fair|events?|resources|guide)|diversity|inclusion|equal opportunit|"
    r"faqs?|frequently asked|talent (community|network|pool)|job alerts?|saved jobs|my applications|candidate (portal|home|login)|"
    r"privacy|cookie|terms|accessibility|sitemap|press|investors?|newsroom|events|webinars?|blog|news|stories)\b", re.I)
TAIL = re.compile(r"\b(careers?|jobs|vacancies|opportunities|recruitment|hiring)\s*$", re.I)
JOB_PATH = re.compile(
    r"/(remote-jobs?|jobs?|vacanc(y|ies)|positions?|openings?|postings?|listings?|requisitions?|roles?|opportunit(y|ies)|careers?/job|job-details?|jobdetails?)"
    r"/(?!(vacancies|careers|jobs)-(at|in)\b)(?=[^/?#]*(\d|[a-z0-9]+-[a-z0-9]+-[a-z0-9]+))[^/?#]+", re.I)
JOB_QUERY = ("job_id", "jobid", "job", "id", "req", "reqid", "requisitionid", "filters[job_id]", "gh_jid", "lever-source", "vacancyid")


def looks_like_job_url(url):
    p = urlparse(url or "")
    if JOB_PATH.search(p.path):
        return True
    q = {k.lower() for k in parse_qs(p.query)}
    return any(k in q for k in JOB_QUERY)


def is_junk(title, url=""):
    """True for anything that is not an individual job advert."""
    t = " ".join((title or "").split())
    if len(re.findall(r"[A-Za-z]", t)) < 4 or len(t) > 160:
        return True
    if URLISH.search(t) or GENERIC.match(t) or PAGEISH.search(t):
        return True
    if url:
        p = urlparse(url)
        q = parse_qs(p.query)
        if BAD_PATH.search(p.path) or "page" in q or "q" in q or "search" in q:
            return True
        if not [s for s in p.path.split("/") if s] and not p.query:
            return True
        if looks_like_job_url(url):
            return False  # a single job advert, e.g. /job/manager-investor-relations-deloitte
        if INFO.search(p.path.replace("-", " ").replace("_", " ")):
            return True
    if INFO.search(t) and not ROLE.search(t):
        return True
    if TAIL.search(t) and not ROLE.search(TAIL.sub("", t)):
        return True
    return not ROLE.search(t)


def _field(M, names, types):
    by = {f.name: f for f in M._meta.concrete_fields}
    for n in names:
        f = by.get(n)
        if f is not None and isinstance(f, types):
            return f
    return None


def job_models():
    """[(model, title_field, url_field, deadline_field, user_owned)]"""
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
        if t:
            out.append((M, t, u, d, M._meta.label == "jobsites.JobLink"))
    return out


def _referenced(obj):
    for rel in obj._meta.related_objects:
        if not rel.auto_created or rel.related_model._meta.app_label in SKIP:
            continue
        try:
            if rel.one_to_many or rel.many_to_many:
                if getattr(obj, rel.get_accessor_name()).exists():
                    return True
            elif rel.one_to_one and rel.related_model._default_manager.filter(**{rel.field.name: obj}).exists():
                return True
        except Exception:
            return True
    return False


def _host(url):
    h = urlparse(url or "").netloc.lower()
    return h[4:] if h.startswith("www.") else h


def _site_hosts():
    """Domains of saved job sites. Jobs from the job APIs on other domains are never link-filtered."""
    try:
        JS = apps.get_model("jobsites.JobSite")
        return {_host(u) for u in JS._default_manager.values_list("url", flat=True)}
    except LookupError:
        return set()


def _cut(field, day):
    if isinstance(field, models.DateTimeField):
        dt = datetime.combine(day, time.min)
        return timezone.make_aware(dt) if settings.USE_TZ else dt
    return day


def clean(dry=False):
    report = {
        "junk": 0,
        "expired_deleted": 0,
        "expired_hidden": 0,
        "kept_in_pipelines": 0,
    }

    today = timezone.localdate()

    def working_days(start_date, end_date):
        if not start_date or start_date >= end_date:
            return 0

        count = 0
        current = start_date

        while current < end_date:
            current += timedelta(days=1)
            if current.weekday() < 5:
                count += 1

        return count

    for M, tf, uf, df, owned in job_models():
        mgr = M._default_manager

        # Preserve the existing link-only filtering.
        if not owned:
            fields = ["pk", tf.name] + ([uf.name] if uf else [])

            hosts = (
                _site_hosts()
                if M._meta.label != "jobsites.SiteListing"
                else None
            )

            ids = [
                o.pk
                for o in mgr.only(*fields)
                if (
                    hosts is None
                    or _host(
                        getattr(o, uf.name) if uf else ""
                    ) in hosts
                )
                and is_junk(
                    getattr(o, tf.name),
                    getattr(o, uf.name) if uf else "",
                )
            ]

            report["junk"] += len(ids)

            if ids and not dry:
                for i in range(0, len(ids), 500):
                    mgr.filter(
                        pk__in=ids[i:i + 500]
                    ).delete()

        posted_field = _field(
            M,
            POSTED_NAMES,
            (models.DateField, models.DateTimeField),
        )

        active_field = _field(
            M,
            ACTIVE_NAMES,
            (models.BooleanField,),
        )

        pinned_field = _field(
            M,
            ["is_pinned", "pinned"],
            (models.BooleanField,),
        )

        for job in mgr.all().iterator():
            if pinned_field and getattr(
                job, pinned_field.name, False
            ):
                continue

            deadline = (
                getattr(job, df.name)
                if df is not None
                else None
            )

            if isinstance(deadline, datetime):
                deadline = timezone.localtime(
                    deadline
                ).date() if timezone.is_aware(
                    deadline
                ) else deadline.date()

            if deadline is not None:
                # An explicit deadline overrides the age rule.
                expired = deadline < today
            else:
                posted = (
                    getattr(job, posted_field.name)
                    if posted_field is not None
                    else None
                )

                if isinstance(posted, datetime):
                    posted = timezone.localtime(
                        posted
                    ).date() if timezone.is_aware(
                        posted
                    ) else posted.date()

                # Seven completed working days.
                expired = (
                    posted is not None
                    and working_days(posted, today) > 7
                )

            if not expired:
                continue

            if not owned and _referenced(job):
                report["kept_in_pipelines"] += 1

                if active_field is not None:
                    if getattr(job, active_field.name):
                        report["expired_hidden"] += 1

                        if not dry:
                            mgr.filter(pk=job.pk).update(
                                **{active_field.name: False}
                            )

                continue

            report["expired_deleted"] += 1

            if not dry:
                job.delete()

    return report



def _on_listing(sender, instance, created, **kw):
    if created and is_junk(instance.title, instance.url):
        instance.delete()


post_save.connect(_on_listing, sender="jobsites.SiteListing", dispatch_uid="kn_jobclean_listing")

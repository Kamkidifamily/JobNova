"""KaziNova job hygiene.

The scheduled job-sync workflow and Render deploy call ``kn_clean_jobs``. Web
requests never start cleanup work. Obvious navigation/category links are removed,
expired deadlines win, and listings without a deadline expire after seven
completed weekdays. Jobs referenced by an application are hidden, not deleted.
"""
import re
from datetime import date, datetime
from urllib.parse import parse_qs, urlparse

from django.apps import apps
from django.db import models
from django.utils import timezone

URLISH = re.compile(r"^(https?://|www\.)|^[\w.-]+\.(com|co\.ke|ke|org|net|io|info|africa|co)(/\S*)?$", re.I)
GENERIC = re.compile(
    r"^(apply( now| here| online)?|view( job| jobs| details| all| more| company profile)?|read more|more( details| info)?|details|"
    r"click here|see (all|more)|log ?in|sign ?(in|up)|register|home|next|prev(ious)?|back|jobs?|careers?|vacanc(y|ies)|"
    r"all jobs|browse( all)? jobs|latest jobs|search( jobs)?|job alerts?|post a job|employers?|contact( us)?|about( us)?|"
    r"privacy|terms|faq|help|subscribe|share|download|learn more|find out more)\W*$", re.I)
PAGE_TITLE = re.compile(
    r"^(vacancies|careers|jobs|opportunities)\s+(at|in|for|with|from)\b|"
    r"^(human resources?|finance|education|engineering|it|telecom|sales|marketing|health|ngo)\s+jobs\s+in\b|"
    r"\b(job category|all vacancies|all opportunities)\b", re.I)
BAD_PATH = re.compile(r"/(category|categories|tag|tags|page|search|job-category|location|locations|industry|industries|"
                      r"employers?|companies|company-list|login|signin|register|signup|about|contact|privacy|terms|faq|blog|news)(/|$)", re.I)
INFO = re.compile(
    r"\b(application process|how to apply|hiring process|recruitment process|interview tips|our values|life at|working at|"
    r"meet (the|our) team|career (areas|paths?|tips|advice|fair|events?|resources|guide)|talent (community|network|pool)|"
    r"candidate (portal|home|login)|privacy|cookie|terms|accessibility|sitemap|press|newsroom|webinars?|blog)\b", re.I)
JOB_PATH = re.compile(r"/(job|jobs|vacancy|vacancies|position|positions|opening|openings|posting|postings|listing|listings|role|roles)/[^/?#]+", re.I)
JOB_QUERY = {"job_id", "jobid", "job", "id", "req", "reqid", "requisitionid", "gh_jid", "vacancyid"}
DEADLINE_NAMES = ["deadline", "closing_date", "close_date", "closes_at", "closes_on", "expires_at", "expiry_date",
                  "expiration_date", "application_deadline", "apply_by", "due_date", "valid_through", "end_date"]
ACTIVE_NAMES = ["is_active", "active", "is_open", "open", "published", "is_published", "visible"]
POSTED_NAMES = ["posted_at", "posted_on", "posted_date", "created_at", "created_on", "created", "date_posted", "discovered_at", "found_at"]
SKIP = {"auth", "admin", "contenttypes", "sessions", "sites", "account", "socialaccount", "mfa", "usersessions", "kn_ops", "staffdesk"}
WORKING_DAYS = 7


def looks_like_job_url(url):
    parsed = urlparse(url or "")
    if JOB_PATH.search(parsed.path):
        return True
    query = {key.lower() for key in parse_qs(parsed.query)}
    return bool(query & JOB_QUERY)


def is_junk(title, url=""):
    """Reject only high-confidence navigation/info pages; keep unfamiliar real role titles."""
    text = " ".join((title or "").split())
    if len(re.findall(r"[A-Za-z]", text)) < 4 or len(text) > 220:
        return True
    if URLISH.search(text) or GENERIC.match(text) or PAGE_TITLE.search(text) or INFO.search(text):
        return True
    parsed = urlparse(url or "")
    if url:
        query = parse_qs(parsed.query)
        if BAD_PATH.search(parsed.path) or {"page", "q", "search"} & {k.lower() for k in query}:
            return True
        if not [part for part in parsed.path.split("/") if part] and not parsed.query:
            return True
    # A single-advert URL is strong evidence. Otherwise keep a plausible descriptive
    # title rather than relying on an English-only role dictionary.
    return False


def working_days_between(start, end):
    """Completed Monday-Friday days after start and through end."""
    if not start or end <= start:
        return 0
    return sum(1 for offset in range(1, (end - start).days + 1)
               if (start.fromordinal(start.toordinal() + offset)).weekday() < 5)


def _as_date(value):
    if isinstance(value, datetime):
        return timezone.localtime(value).date() if timezone.is_aware(value) else value.date()
    return value if isinstance(value, date) else None


def _field(model, names, types):
    fields = {field.name: field for field in model._meta.concrete_fields}
    for name in names:
        field = fields.get(name)
        if field is not None and isinstance(field, types):
            return field
    return None


def job_models():
    """Return (model, title, URL, deadline, user-owned) tuples."""
    out = []
    try:
        from .bridge import job_model
        primary = job_model()
    except Exception:
        primary = None
    candidates = [primary] if primary else []
    for label in ("jobsites.SiteListing", "jobsites.JobLink"):
        try:
            candidates.append(apps.get_model(label))
        except LookupError:
            pass
    for model in candidates:
        title = _field(model, ["title", "job_title", "name", "role"], (models.CharField, models.TextField))
        url = _field(model, ["url", "apply_url", "source_url", "job_url", "link", "external_url", "listing_url", "application_url"], (models.URLField, models.CharField, models.TextField))
        deadline = _field(model, DEADLINE_NAMES, (models.DateField, models.DateTimeField))
        if title:
            out.append((model, title, url, deadline, model._meta.label == "jobsites.JobLink"))
    return out


def _referenced(obj):
    for relation in obj._meta.related_objects:
        if not relation.auto_created or relation.related_model._meta.app_label in SKIP:
            continue
        try:
            if relation.one_to_many or relation.many_to_many:
                if getattr(obj, relation.get_accessor_name()).exists():
                    return True
            elif relation.one_to_one and relation.related_model._default_manager.filter(**{relation.field.name: obj}).exists():
                return True
        except Exception:
            return True
    return False


def clean(dry=False):
    report = {"junk": 0, "expired_deleted": 0, "expired_hidden": 0, "kept_in_pipelines": 0}
    today = timezone.localdate()
    for model, title_field, url_field, deadline_field, user_owned in job_models():
        queryset = model._default_manager.all()
        if not user_owned:
            junk_ids = [obj.pk for obj in queryset.only("pk", title_field.name, *([url_field.name] if url_field else [])).iterator()
                        if is_junk(getattr(obj, title_field.name), getattr(obj, url_field.name) if url_field else "")]
            report["junk"] += len(junk_ids)
            if junk_ids and not dry:
                for offset in range(0, len(junk_ids), 500):
                    model._default_manager.filter(pk__in=junk_ids[offset:offset + 500]).delete()

        posted_field = _field(model, POSTED_NAMES, (models.DateField, models.DateTimeField))
        if deadline_field is None and posted_field is None:
            continue
        active_field = _field(model, ACTIVE_NAMES, (models.BooleanField,))
        for obj in model._default_manager.all().iterator():
            deadline = _as_date(getattr(obj, deadline_field.name, None)) if deadline_field else None
            posted = _as_date(getattr(obj, posted_field.name, None)) if posted_field else None
            # A supplied deadline always takes priority over the seven-working-day rule.
            expired = deadline < today if deadline else bool(posted and working_days_between(posted, today) > WORKING_DAYS)
            if not expired:
                continue
            if not user_owned and _referenced(obj):
                report["kept_in_pipelines"] += 1
                if active_field is not None and getattr(obj, active_field.name):
                    report["expired_hidden"] += 1
                    if not dry:
                        model._default_manager.filter(pk=obj.pk).update(**{active_field.name: False})
                continue
            report["expired_deleted"] += 1
            if not dry:
                obj.delete()
    return report

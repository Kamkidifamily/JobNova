import re
import secrets
from datetime import timedelta
from urllib.parse import urlparse

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
try:
    from django_ratelimit.decorators import ratelimit
except ImportError:
    def ratelimit(*args, **kwargs):
        return lambda view: view

from .forms import ApplicationNotesForm, CVTemplateForm, ProfileLinkForm, RefereeForm, SmsRecoveryConfirmForm, SmsRecoveryRequestForm, UserProfileForm
from .locations import CONTINENT_LOCATIONS
from .models import Application, CVTemplate, Job, JobClick, JobSource, PasswordRecoveryCode, ProfileLink, Referee, SavedDocument, UserProfile
from .recovery import send_recovery_sms
from .services import build_match, tailor_documents


def landing(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "landing.html", {"job_count": Job.objects.filter(is_active=True).count(), "source_count": JobSource.objects.filter(is_active=True).count()})


def basic_signup(request):
    """Development fallback when django-allauth has not been installed yet."""
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        # Production uses allauth's mandatory verification email. This fallback still
        # sends a first-signup confirmation when allauth is unavailable.
        from django.core.mail import send_mail
        send_mail(
            "Welcome to KaziNova",
            "Your KaziNova account has been created successfully. You can now sign in and complete your Career library.",
            None,
            [user.email] if user.email else [],
            fail_silently=True,
        )
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return redirect("dashboard")
    return render(request, "account/signup_fallback.html", {"form": form})


def profile_strength(user):
    profile, _ = UserProfile.objects.get_or_create(user=user, defaults={"email": user.email})
    fields = [profile.full_name, profile.headline, profile.professional_summary, profile.skills, profile.experience, profile.education]
    completed = sum(bool((x or "").strip()) for x in fields)
    completed += bool(user.referees.filter(is_available=True).exists())
    return round(completed / (len(fields) + 1) * 100)


@login_required
def dashboard(request):
    qs = Job.objects.filter(is_active=True).select_related("source")
    applications = Application.objects.filter(user=request.user).select_related("job")
    context = {
        "jobs": qs[:6], "total_jobs": qs.count(), "applications": applications[:5],
        "saved": applications.filter(status="saved").count(),
        "active": applications.exclude(status__in=["saved", "closed"]).count(),
        "interviews": applications.filter(status="interview").count(),
        "profile_strength": profile_strength(request.user),
    }
    return render(request, "jobs/dashboard.html", context)


@login_required
def job_list(request):
    jobs = Job.objects.filter(is_active=True).select_related("source")
    q = request.GET.get("q", "").strip()
    location = request.GET.get("location", "").strip()
    continent = request.GET.get("continent", "").strip()
    work_mode = request.GET.get("work_mode", "").strip()
    employment_type = request.GET.get("employment_type", "").strip()
    source = request.GET.get("source", "").strip()

    # Match any meaningful search term instead of requiring every word to occur.
    # This makes searches such as "Python analyst" find either a Python role or
    # an analyst role, while still searching title, company, description and requirements.
    terms = list(dict.fromkeys(term for term in q.split() if len(term) > 1))[:8]
    if terms:
        query = Q()
        for term in terms:
            query |= (Q(title__icontains=term) | Q(company__icontains=term) |
                      Q(description__icontains=term) | Q(requirements__icontains=term))
        jobs = jobs.filter(query)
    if location:
        jobs = jobs.filter(location__iexact=location)
    if continent:
        jobs = jobs.filter(continent__iexact=continent)
    if work_mode:
        jobs = jobs.filter(work_mode__iexact=work_mode)
    if employment_type:
        jobs = jobs.filter(employment_type__iexact=employment_type)
    if source:
        jobs = jobs.filter(source_id=source)
    if request.GET.get("remote"):
        jobs = jobs.filter(Q(work_mode__icontains="remote") | Q(location__icontains="remote"))

    sort = request.GET.get("sort", "newest")
    if sort == "deadline":
        jobs = jobs.filter(deadline__isnull=False, deadline__gte=timezone.localdate()).order_by("deadline", "-posted_at", "-created_at")
    else:
        sort = "newest"
        jobs = jobs.order_by("-posted_at", "-created_at")

    page_obj = Paginator(jobs.distinct(), 24).get_page(request.GET.get("page"))
    query_params = request.GET.copy()
    query_params.pop("page", None)
    values = Job.objects.filter(is_active=True)
    context = {
        "page_obj": page_obj, "jobs": page_obj.object_list, "q": q, "location": location,
        "continent": continent, "continent_locations": CONTINENT_LOCATIONS, "sort": sort,
        "work_mode": work_mode, "employment_type": employment_type, "source": source,
        "locations": values.exclude(location="").values_list("location", flat=True).order_by("location").distinct(),
        "work_modes": values.exclude(work_mode="").values_list("work_mode", flat=True).order_by("work_mode").distinct(),
        "employment_types": values.exclude(employment_type="").values_list("employment_type", flat=True).order_by("employment_type").distinct(),
        "sources": JobSource.objects.filter(is_active=True).order_by("name"),
        "filter_query": query_params.urlencode(),
        "active_filter_count": sum(bool(x) for x in [q, location, continent, work_mode, employment_type, source, request.GET.get("remote")]),
    }
    return render(request, "jobs/job_list.html", context)


@login_required
def job_detail(request, pk):
    job = get_object_or_404(Job.objects.select_related("source"), pk=pk, is_active=True)
    app = Application.objects.filter(user=request.user, job=job).first()
    profile, _ = UserProfile.objects.get_or_create(user=request.user, defaults={"email": request.user.email})
    score, matched, missing = build_match(profile, job)
    if request.method == "POST":
        app, _ = Application.objects.get_or_create(user=request.user, job=job)
        app.status = "preparing"
        app.match_score, app.matched_keywords, app.missing_keywords = score, matched, missing
        app.save()
        messages.success(request, "Job added to your pipeline. Requirements and match insights are ready.")
        return redirect("document_studio", app.pk)
    return render(request, "jobs/job_detail.html", {"job": job, "application": app, "score": score, "matched": matched, "missing": missing})


@login_required
def apply_redirect(request, pk):
    job = get_object_or_404(Job, pk=pk, is_active=True)
    parsed = urlparse(job.apply_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return HttpResponseBadRequest("This job does not have a valid application link.")
    JobClick.objects.create(user=request.user, job=job)
    return redirect(job.apply_url)


@login_required
def pipeline(request):
    apps = Application.objects.filter(user=request.user).select_related("job", "job__source")
    columns = [(key, label, apps.filter(status=key)) for key, label in Application.STATUSES if key != "closed"]
    return render(request, "jobs/pipeline.html", {"columns": columns})


@login_required
@require_POST
def update_status(request, pk):
    app = get_object_or_404(Application, pk=pk, user=request.user)
    valid = {x[0] for x in Application.STATUSES}
    status = request.POST.get("status")
    if status not in valid:
        return HttpResponseBadRequest("Invalid status")
    app.status = status
    if status == "applied" and not app.applied_at:
        app.applied_at = timezone.now()
    app.save(update_fields=["status", "applied_at", "updated_at"])
    messages.success(request, f"Moved to {app.get_status_display()}.")
    return redirect(request.POST.get("next") or "pipeline")


@login_required
def library(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user, defaults={"email": request.user.email})
    profile_form = UserProfileForm(instance=profile, prefix="profile")
    template_form = CVTemplateForm(prefix="template")
    link_form = ProfileLinkForm(prefix="link")
    referee_form = RefereeForm(prefix="referee")
    if request.method == "POST":
        if "save_profile" in request.POST:
            profile_form = UserProfileForm(request.POST, instance=profile, prefix="profile")
            if profile_form.is_valid():
                profile_form.save(); messages.success(request, "Career profile updated."); return redirect("library")
        elif "save_template" in request.POST:
            template_form = CVTemplateForm(request.POST, request.FILES, prefix="template")
            if template_form.is_valid():
                obj = template_form.save(commit=False); obj.user = request.user; obj.save(); messages.success(request, "CV template added."); return redirect("library")
        elif "add_link" in request.POST:
            link_form = ProfileLinkForm(request.POST, prefix="link")
            if link_form.is_valid():
                obj = link_form.save(commit=False); obj.user = request.user; obj.save(); messages.success(request, "Professional link added."); return redirect("library")
        elif "add_referee" in request.POST:
            referee_form = RefereeForm(request.POST, prefix="referee")
            if referee_form.is_valid():
                obj = referee_form.save(commit=False); obj.user = request.user; obj.save(); messages.success(request, "Referee added."); return redirect("library")
    return render(request, "jobs/library.html", {
        "profile_form": profile_form, "template_form": template_form, "link_form": link_form,
        "referee_form": referee_form, "referees": request.user.referees.all(),
        "templates": request.user.cv_templates.all(), "profile_links": request.user.profile_links.all(),
        "saved_documents": request.user.saved_documents.select_related("application")[:50],
        "strength": profile_strength(request.user), "theme_choices": UserProfile.THEMES,
    })


@login_required
@require_POST
def delete_profile_link(request, pk):
    get_object_or_404(ProfileLink, pk=pk, user=request.user).delete()
    messages.success(request, "Link removed.")
    return redirect("library")




@login_required
@require_POST
def delete_referee(request, pk):
    get_object_or_404(Referee, pk=pk, user=request.user).delete()
    messages.success(request, "Referee removed.")
    return redirect("library")


@login_required
def saved_document_detail(request, pk):
    document = get_object_or_404(SavedDocument, pk=pk, user=request.user)
    if request.method == "POST":
        document.title = request.POST.get("title", document.title).strip()[:220] or document.title
        document.content = request.POST.get("content", document.content)
        document.save(update_fields=["title", "content", "updated_at"])
        messages.success(request, "Saved document updated.")
        return redirect("saved_document_detail", document.pk)
    return render(request, "jobs/saved_document.html", {"document": document})


@login_required
def download_saved_document(request, pk):
    document = get_object_or_404(SavedDocument, pk=pk, user=request.user)
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", document.title).strip("-") or "kazinova-document"
    response = HttpResponse(document.content, content_type="text/plain; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{safe}.txt"'
    return response


@login_required
@require_POST
def delete_saved_document(request, pk):
    get_object_or_404(SavedDocument, pk=pk, user=request.user).delete()
    messages.success(request, "Saved document deleted.")
    return redirect("library")


@login_required
@require_POST
def set_theme(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user, defaults={"email": request.user.email})
    valid = {key for key, _ in UserProfile.THEMES}
    theme = request.POST.get("theme")
    if theme not in valid:
        return HttpResponseBadRequest("Invalid theme")
    profile.theme = theme
    profile.save(update_fields=["theme", "updated_at"])
    messages.success(request, "Theme preference saved.")
    return redirect(request.POST.get("next") or "dashboard")


@login_required
def document_studio(request, pk):
    app = get_object_or_404(Application.objects.select_related("job"), pk=pk, user=request.user)
    profile, _ = UserProfile.objects.get_or_create(user=request.user, defaults={"email": request.user.email})
    templates = request.user.cv_templates.all()
    referees = request.user.referees.filter(is_available=True)
    if request.method == "POST":
        template = templates.filter(pk=request.POST.get("template_id")).first()
        selected_referees = referees if request.POST.get("include_referees") else []
        docs = tailor_documents(profile, app.job, template=template, referees=selected_referees,
                                emphasis=request.POST.get("emphasis", "")[:500])
        app.match_score, app.matched_keywords, app.missing_keywords = docs["score"], docs["matched"], docs["missing"]
        app.tailored_cv, app.cover_letter, app.status = docs["cv"], docs["cover_letter"], "ready"
        app.save()
        messages.success(request, "Tailored CV and cover letter generated from your saved evidence. Review before applying.")
        return redirect("document_studio", app.pk)
    return render(request, "jobs/document_studio.html", {
        "application": app, "profile": profile, "notes_form": ApplicationNotesForm(instance=app),
        "templates": templates, "available_referees": referees,
        "saved_documents": request.user.saved_documents.filter(application=app)[:10],
    })


@login_required
@require_POST
def save_documents(request, pk):
    app = get_object_or_404(Application, pk=pk, user=request.user)
    app.tailored_cv = request.POST.get("tailored_cv", "")
    app.cover_letter = request.POST.get("cover_letter", "")
    app.notes = request.POST.get("notes", "")
    app.save()
    action = request.POST.get("action", "save")
    if action in {"save_cv_copy", "save_cover_copy"}:
        is_cv = action == "save_cv_copy"
        kind = "cv" if is_cv else "cover_letter"
        content = app.tailored_cv if is_cv else app.cover_letter
        if not content.strip():
            messages.error(request, "Generate or enter the document before saving a copy.")
        else:
            label = "CV" if is_cv else "Cover letter"
            SavedDocument.objects.create(
                user=request.user, application=app, document_type=kind,
                title=f"{label} — {app.job.title} at {app.job.company}",
                content=content, job_title=app.job.title, company=app.job.company,
            )
            messages.success(request, f"{label} copy saved to your Career library.")
    else:
        messages.success(request, "Application documents saved.")
    return redirect("document_studio", app.pk)


@login_required
def sources(request):
    return render(request, "jobs/sources.html", {"sources": JobSource.objects.filter(is_active=True).order_by("market", "name")})


@ratelimit(key="ip", rate="5/h", method="POST", block=True)
def sms_recovery_request(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SmsRecoveryRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        identifier = form.cleaned_data["identifier"].strip()
        user = User.objects.filter(Q(username__iexact=identifier) | Q(email__iexact=identifier) | Q(career_profile__phone=identifier)).distinct().first()
        if user and hasattr(user, "career_profile") and user.career_profile.phone:
            code = f"{secrets.randbelow(1_000_000):06d}"
            recovery = PasswordRecoveryCode.objects.create(user=user, code_hash=make_password(code), expires_at=timezone.now() + timedelta(minutes=10))
            request.session["sms_recovery_id"] = recovery.pk
            try:
                send_recovery_sms(user.career_profile.phone, code)
            except Exception:
                pass
        messages.info(request, "If a matching account with SMS recovery exists, a code has been sent. It expires in 10 minutes.")
        return redirect("sms_recovery_confirm")
    return render(request, "registration/sms_recovery_request.html", {"form": form})


@ratelimit(key="ip", rate="10/h", method="POST", block=True)
def sms_recovery_confirm(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SmsRecoveryConfirmForm(request.POST or None)
    recovery_id = request.session.get("sms_recovery_id")
    if request.method == "POST" and form.is_valid() and recovery_id:
        recovery = PasswordRecoveryCode.objects.filter(pk=recovery_id, used_at__isnull=True).select_related("user").first()
        if recovery and recovery.expires_at > timezone.now() and recovery.attempts < 5:
            recovery.attempts += 1
            recovery.save(update_fields=["attempts"])
            if check_password(form.cleaned_data["code"], recovery.code_hash):
                recovery.user.set_password(form.cleaned_data["new_password1"])
                recovery.user.save(update_fields=["password"])
                recovery.used_at = timezone.now(); recovery.save(update_fields=["used_at"])
                request.session.pop("sms_recovery_id", None)
                login(request, recovery.user, backend="django.contrib.auth.backends.ModelBackend")
                messages.success(request, "Your password has been changed securely.")
                return redirect("dashboard")
        form.add_error("code", "The code is invalid or expired.")
    return render(request, "registration/sms_recovery_confirm.html", {"form": form})

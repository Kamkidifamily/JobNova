from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse

class UserProfile(models.Model):
    THEMES = [("ocean", "Ocean Sunset"), ("midnight", "Midnight Focus"), ("savanna", "Savanna Light"), ("orchid", "Orchid Studio")]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="career_profile")
    full_name = models.CharField(max_length=160, blank=True)
    headline = models.CharField(max_length=220, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True, help_text="Use international format, for example +254700000000")
    location = models.CharField(max_length=120, blank=True, default="Nairobi, Kenya")
    linkedin_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)
    professional_summary = models.TextField(blank=True)
    skills = models.TextField(blank=True, help_text="Comma-separated skills")
    experience = models.TextField(blank=True, help_text="Use one role or achievement per line")
    education = models.TextField(blank=True)
    certifications = models.TextField(blank=True)
    theme = models.CharField(max_length=20, choices=THEMES, default="ocean")
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self): return self.full_name or self.user.username

class Referee(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="referees")
    full_name = models.CharField(max_length=160)
    job_title = models.CharField(max_length=160, blank=True)
    organization = models.CharField(max_length=180, blank=True)
    relationship = models.CharField(max_length=160, blank=True, help_text="For example, former manager or academic supervisor")
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    is_available = models.BooleanField(default=True, help_text="Include this referee when generating a CV")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return self.full_name


class ProfileLink(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="profile_links")
    label = models.CharField(max_length=80)
    url = models.URLField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["label"]
    def __str__(self): return f"{self.label} — {self.user}"

class CVTemplate(models.Model):
    LAYOUTS = [("classic", "Classic"), ("modern", "Modern"), ("compact", "Compact")]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="cv_templates")
    name = models.CharField(max_length=100)
    layout = models.CharField(max_length=20, choices=LAYOUTS, default="modern")
    accent_color = models.CharField(max_length=7, default="#0E7490")
    instructions = models.TextField(blank=True)
    source_file = models.FileField(upload_to="cv_templates/", blank=True, validators=[FileExtensionValidator(["pdf", "doc", "docx", "odt"])])
    is_default = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self): return self.name

class JobSource(models.Model):
    SOURCE_TYPES = [("api", "API"), ("link", "Application site")]
    name = models.CharField(max_length=120, unique=True)
    url = models.URLField()
    api_url = models.URLField(blank=True)
    market = models.CharField(max_length=80, default="Global")
    source_type = models.CharField(max_length=20, choices=SOURCE_TYPES, default="link")
    is_active = models.BooleanField(default=True)
    last_synced_at = models.DateTimeField(null=True, blank=True)
    def __str__(self): return self.name

class Job(models.Model):
    source = models.ForeignKey(JobSource, on_delete=models.SET_NULL, null=True, related_name="jobs")
    external_id = models.CharField(max_length=180)
    title = models.CharField(max_length=220, db_index=True)
    company = models.CharField(max_length=180, db_index=True)
    location = models.CharField(max_length=160, blank=True, db_index=True)
    continent = models.CharField(max_length=40, blank=True, db_index=True)
    work_mode = models.CharField(max_length=40, blank=True, db_index=True)
    employment_type = models.CharField(max_length=80, blank=True)
    salary = models.CharField(max_length=120, blank=True)
    description = models.TextField()
    requirements = models.TextField(blank=True)
    apply_url = models.URLField(max_length=700)
    posted_at = models.DateTimeField(null=True, blank=True, db_index=True)
    deadline = models.DateField(null=True, blank=True, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["source", "external_id"], name="unique_source_job")]
        ordering = ["-posted_at", "-created_at"]
        indexes = [models.Index(fields=["is_active", "-posted_at"], name="job_active_posted_idx")]
    def __str__(self): return f"{self.title} · {self.company}"
    def get_absolute_url(self): return reverse("job_detail", args=[self.pk])

class Application(models.Model):
    STATUSES = [("saved", "Saved"), ("preparing", "Preparing"), ("ready", "Ready to apply"), ("applied", "Applied"), ("interview", "Interview"), ("offer", "Offer"), ("closed", "Closed")]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="applications")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    status = models.CharField(max_length=20, choices=STATUSES, default="saved")
    match_score = models.PositiveSmallIntegerField(default=0)
    matched_keywords = models.JSONField(default=list, blank=True)
    missing_keywords = models.JSONField(default=list, blank=True)
    tailored_cv = models.TextField(blank=True)
    cover_letter = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    applied_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "job"], name="unique_user_job")]
        ordering = ["-updated_at"]
    def __str__(self): return f"{self.user} — {self.job}"

class SavedDocument(models.Model):
    DOCUMENT_TYPES = [("cv", "Tailored CV"), ("cover_letter", "Cover letter")]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_documents")
    application = models.ForeignKey(Application, on_delete=models.SET_NULL, null=True, blank=True, related_name="saved_documents")
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPES)
    title = models.CharField(max_length=220)
    content = models.TextField()
    job_title = models.CharField(max_length=220, blank=True)
    company = models.CharField(max_length=180, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["user", "document_type", "-updated_at"], name="saved_doc_user_type_idx")]

    def __str__(self):
        return self.title


class SavedSearch(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_searches")
    name = models.CharField(max_length=100)
    keywords = models.CharField(max_length=240)
    location = models.CharField(max_length=120, blank=True)
    remote_only = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name

class JobClick(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="job_clicks")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="clicks")
    clicked_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        indexes = [models.Index(fields=["job", "-clicked_at"], name="job_click_job_time_idx")]

class PasswordRecoveryCode(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="password_recovery_codes")
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-created_at"]

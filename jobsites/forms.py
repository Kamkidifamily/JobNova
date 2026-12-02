from django import forms
from django.db.models import Q

from .models import Category, JobLink, JobSite
from .scanner import UnsafeURL, check_url

MAX_CATEGORIES = 30


def categories_for(user):
    return Category.objects.filter(Q(owner__isnull=True) | Q(owner=user))


def _safe(url):
    url = url.strip()
    try:
        check_url(url)
    except UnsafeURL as e:
        raise forms.ValidationError(str(e))
    return url


class _CategoryMixin:
    """Adds a category dropdown plus a 'or create a new one' box."""

    def _setup_group(self, user):
        self.user = user
        self.fields["group"].queryset = categories_for(user)
        self.fields["group"].required = False
        self.fields["group"].empty_label = "No category"
        self.fields["new_category"] = forms.CharField(
            required=False, max_length=40,
            widget=forms.TextInput(attrs={"placeholder": "or type a new one"}))

    def clean(self):
        data = super().clean()
        name = " ".join((data.get("new_category") or "").split())
        if name:
            existing = categories_for(self.user).filter(name__iexact=name).first()
            if existing:
                data["group"] = existing
            elif Category.objects.filter(owner=self.user).count() >= MAX_CATEGORIES:
                raise forms.ValidationError("You can create up to %d categories." % MAX_CATEGORIES)
            else:
                data["group"] = Category(owner=self.user, name=name[:40])
        return data

    def save(self, commit=True):
        grp = self.cleaned_data.get("group")
        if grp is not None and grp.pk is None:
            grp.save()
        self.instance.group = grp
        return super().save(commit)


class JobSiteForm(_CategoryMixin, forms.ModelForm):
    class Meta:
        model = JobSite
        fields = ["url", "name", "group", "is_global"]
        widgets = {"url": forms.URLInput(attrs={"placeholder": "https://company.com/careers"}),
                   "name": forms.TextInput(attrs={"placeholder": "Optional"})}
        labels = {"url": "Job board or careers page", "group": "Category", "is_global": "Share with all users"}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["name"].required = False
        self._setup_group(user)
        if not (user and user.is_staff):
            self.fields.pop("is_global")

    def clean_url(self):
        return _safe(self.cleaned_data["url"])


class JobLinkForm(_CategoryMixin, forms.ModelForm):
    class Meta:
        model = JobLink
        fields = ["url", "title", "company", "location", "group", "deadline", "notes"]
        widgets = {
            "url": forms.URLInput(attrs={"placeholder": "https://.../job/finance-officer"}),
            "title": forms.TextInput(attrs={"placeholder": "Leave blank to read it from the page"}),
            "company": forms.TextInput(attrs={"placeholder": "Optional"}),
            "location": forms.TextInput(attrs={"placeholder": "e.g. Nairobi"}),
            "deadline": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2, "placeholder": "Optional notes"}),
        }
        labels = {"url": "Job link", "title": "Job title", "group": "Category"}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        for f in ("title", "company", "location", "deadline", "notes"):
            self.fields[f].required = False
        self._setup_group(user)

    def clean_url(self):
        return _safe(self.cleaned_data["url"])


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "color"]
        widgets = {"name": forms.TextInput(attrs={"placeholder": "e.g. Finance roles"}),
                   "color": forms.Select(choices=[(c, c.title()) for c in
                                                  ["teal", "coral", "amber", "violet", "blue", "green", "rose", "slate"]])}
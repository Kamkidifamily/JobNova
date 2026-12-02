from django import forms
from django.apps import apps
from django.contrib.auth import get_user_model

from .models import UserProfile

User = get_user_model()
ALLAUTH = apps.is_installed("allauth.account")


class AccountForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        if ALLAUTH:  # allauth manages verified emails on its own page
            self.fields.pop("email")

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if email and User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Another account already uses this email.")
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ["headline", "phone", "location", "bio"]
        widgets = {
            "headline": forms.TextInput(attrs={"placeholder": "e.g. Accountant | CPA(K)"}),
            "phone": forms.TextInput(attrs={"placeholder": "+254 7xx xxx xxx", "inputmode": "tel"}),
            "location": forms.TextInput(attrs={"placeholder": "e.g. Nairobi, Kenya"}),
            "bio": forms.Textarea(attrs={"rows": 3, "placeholder": "A short summary about you"}),
        }


class DeleteForm(forms.Form):
    confirm = forms.CharField(label='Type DELETE to confirm')
    password = forms.CharField(widget=forms.PasswordInput, required=False)

    def __init__(self, *a, user=None, **k):
        super().__init__(*a, **k)
        self.user = user
        if not user.has_usable_password():
            self.fields.pop("password")

    def clean(self):
        d = super().clean()
        if (d.get("confirm") or "").strip() != "DELETE":
            raise forms.ValidationError("Type DELETE in capital letters to confirm.")
        if "password" in self.fields and not self.user.check_password(d.get("password") or ""):
            raise forms.ValidationError("Password is incorrect.")
        return d
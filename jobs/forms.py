from django import forms
from django.contrib.auth.password_validation import validate_password
from .models import Application, CVTemplate, ProfileLink, Referee, UserProfile

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        exclude = ["user", "theme"]
        widgets = {k: forms.Textarea(attrs={"rows": 4}) for k in ["professional_summary", "skills", "experience", "education", "certifications"]}

class RefereeForm(forms.ModelForm):
    class Meta:
        model = Referee
        exclude = ["user"]
        widgets = {
            "full_name": forms.TextInput(attrs={"placeholder": "Referee's full name"}),
            "relationship": forms.TextInput(attrs={"placeholder": "Former manager, supervisor, client…"}),
            "email": forms.EmailInput(attrs={"placeholder": "name@example.com"}),
            "phone": forms.TextInput(attrs={"placeholder": "+254…"}),
        }


class ProfileLinkForm(forms.ModelForm):
    class Meta:
        model = ProfileLink
        fields = ["label", "url"]
        widgets = {"label": forms.TextInput(attrs={"placeholder": "GitHub, portfolio, publication…"}), "url": forms.URLInput(attrs={"placeholder": "https://"})}

class CVTemplateForm(forms.ModelForm):
    class Meta:
        model = CVTemplate
        exclude = ["user"]
        widgets = {"accent_color": forms.TextInput(attrs={"type": "color"})}

class ApplicationNotesForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ["notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 4, "placeholder": "Interview notes, contacts, next steps…"})}

class SmsRecoveryRequestForm(forms.Form):
    identifier = forms.CharField(max_length=254, label="Username, email or phone", widget=forms.TextInput(attrs={"autocomplete": "username", "placeholder": "you@example.com or +254…"}))

class SmsRecoveryConfirmForm(forms.Form):
    code = forms.CharField(min_length=6, max_length=6, widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "one-time-code", "placeholder": "6-digit code"}))
    new_password1 = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}), label="New password")
    new_password2 = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}), label="Confirm new password")
    def clean(self):
        data = super().clean()
        if data.get("new_password1") != data.get("new_password2"):
            self.add_error("new_password2", "The passwords do not match.")
        if data.get("new_password1"):
            validate_password(data["new_password1"])
        return data

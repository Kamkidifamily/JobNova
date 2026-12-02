from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .models import Application, Job, JobClick, JobSource, ProfileLink, UserProfile
from .services import build_match, tailor_documents

class KaziNovaTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("demo", email="demo@example.com", password="strong-pass-2026")
        self.profile = UserProfile.objects.get(user=self.user)
        self.profile.full_name = "Amina N."
        self.profile.headline = "Data Analyst"
        self.profile.skills = "Python, SQL, Power BI"
        self.profile.professional_summary = "Analyst using Python and SQL"
        self.profile.experience = "Built Power BI dashboards"
        self.profile.education = "BSc"
        self.profile.phone = "+254700000001"
        self.profile.save()
        source = JobSource.objects.create(name="Test", url="https://example.com")
        self.job = Job.objects.create(source=source, external_id="1", title="Data Analyst", company="Acme", location="Nairobi, Kenya", continent="Africa", description="Use Python and SQL to create dashboards", requirements="Python SQL Power BI", apply_url="https://example.com/jobs/1")

    def test_match_and_documents(self):
        score, matched, missing = build_match(self.profile, self.job)
        self.assertGreater(score, 0)
        docs = tailor_documents(self.profile, self.job)
        self.assertIn("Data Analyst", docs["cv"])
        self.assertIn("Dear Hiring Team", docs["cover_letter"])

    def test_pipeline_flow(self):
        self.client.login(username="demo", password="strong-pass-2026")
        response = self.client.post(reverse("job_detail", args=[self.job.pk]))
        app = Application.objects.get(user=self.user, job=self.job)
        self.assertEqual(app.status, "preparing")
        self.assertRedirects(response, reverse("document_studio", args=[app.pk]))

    def test_dashboard_requires_login_and_landing_is_public(self):
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)
        self.assertContains(self.client.get(reverse("landing")), "A clearer, more confident way")

    def test_keyword_and_continent_filters(self):
        self.client.login(username="demo", password="strong-pass-2026")
        response = self.client.get(reverse("job_list"), {"q": "Python Analyst", "continent": "Africa"})
        self.assertContains(response, "Data Analyst")
        response = self.client.get(reverse("job_list"), {"continent": "Europe"})
        self.assertNotContains(response, "Data Analyst")

    def test_exact_apply_redirect_is_recorded(self):
        self.client.login(username="demo", password="strong-pass-2026")
        response = self.client.get(reverse("apply_redirect", args=[self.job.pk]))
        self.assertRedirects(response, "https://example.com/jobs/1", fetch_redirect_response=False)
        self.assertTrue(JobClick.objects.filter(user=self.user, job=self.job).exists())

    def test_theme_and_profile_link_are_user_scoped(self):
        self.client.login(username="demo", password="strong-pass-2026")
        self.client.post(reverse("set_theme"), {"theme": "midnight"})
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.theme, "midnight")
        link = ProfileLink.objects.create(user=self.user, label="Portfolio", url="https://example.com/portfolio")
        self.client.post(reverse("delete_profile_link", args=[link.pk]))
        self.assertFalse(ProfileLink.objects.filter(pk=link.pk).exists())

    def test_sms_request_does_not_reveal_account_existence(self):
        response = self.client.post(reverse("sms_recovery_request"), {"identifier": "unknown@example.com"}, follow=True)
        self.assertContains(response, "If a matching account with SMS recovery exists")

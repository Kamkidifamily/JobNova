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
        self.assertContains(self.client.get(reverse("landing")), "Find it. Tailor it.")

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

class KaziNovaEnhancementTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("referee-user", email="ref@example.com", password="strong-pass-2026")
        self.profile = self.user.career_profile
        self.profile.full_name = "Amina Njeri"
        self.profile.headline = "Data Analyst"
        self.profile.skills = "Python, SQL, Power BI, stakeholder reporting"
        self.profile.professional_summary = "Data analyst focused on practical reporting and sound decisions."
        self.profile.experience = "Built 12 Power BI dashboards for senior leaders.\nReduced weekly reporting time by 30%."
        self.profile.education = "BSc Information Systems"
        self.profile.save()
        self.source = JobSource.objects.create(name="Enhancement Test", url="https://example.com")
        self.job = Job.objects.create(source=self.source, external_id="enhanced-1", title="Python Reporting Specialist", company="Acme", location="Nairobi, Kenya", continent="Africa", work_mode="Hybrid", employment_type="Full time", description="Build reports and communicate insights", requirements="Python Power BI stakeholder reporting", apply_url="https://example.com/jobs/enhanced")
        self.client.login(username="referee-user", password="strong-pass-2026")

    def test_keyword_filter_matches_any_term_and_new_filters(self):
        response = self.client.get(reverse("job_list"), {"q": "Python unrelatedword", "work_mode": "Hybrid", "employment_type": "Full time", "source": self.source.pk})
        self.assertContains(response, "Python Reporting Specialist")

    def test_referee_can_be_added_and_used_in_tailoring(self):
        from .models import Referee
        referee = Referee.objects.create(user=self.user, full_name="Dr Jane Doe", organization="Example University", relationship="Academic supervisor", email="jane@example.com")
        docs = tailor_documents(self.profile, self.job, referees=[referee])
        self.assertIn("REFEREES", docs["cv"])
        self.assertIn("Dr Jane Doe", docs["cv"])
        self.assertIn("Reduced weekly reporting time by 30%", docs["cover_letter"])

    def test_save_tailored_cv_copy(self):
        from .models import SavedDocument
        app = Application.objects.create(user=self.user, job=self.job, tailored_cv="Tailored evidence")
        response = self.client.post(reverse("save_documents", args=[app.pk]), {"tailored_cv": "Tailored evidence", "cover_letter": "Letter", "action": "save_cv_copy"})
        self.assertRedirects(response, reverse("document_studio", args=[app.pk]))
        self.assertTrue(SavedDocument.objects.filter(user=self.user, document_type="cv", content="Tailored evidence").exists())

    def test_public_health_route_is_lightweight(self):
        self.client.logout()
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")


class JobCleanFilterTests(TestCase):
    def test_keeps_real_jobs_and_removes_directory_pages(self):
        from kn_ops.jobclean import is_junk
        self.assertFalse(is_junk("Manager, Investor Relations", "https://www.myjobmag.co.ke/job/manager-investor-relations-deloitte-consulting"))
        self.assertFalse(is_junk("Gender, Disability Inclusion and Ethics Specialist", "https://www.myjobmag.co.ke/job/gender-disability-inclusion-and-ethics-specialist"))
        self.assertFalse(is_junk("Wartungsfahrer", "https://example.com/jobs/wartungsfahrer-123"))
        self.assertTrue(is_junk("View Company Profile", "https://weworkremotely.com/listing_ads/13/click?pk=abc"))
        self.assertTrue(is_junk("Vacancies at Family Bank Ltd", "https://www.myjobmag.co.ke/jobs/vacancies-at-family-bank-ltd-14"))
        self.assertTrue(is_junk("Human Resource Management Jobs in Kenya", "https://jobwebkenya.com/job-category/human-resource-management-jobs-in-kenya-201"))

    def test_seven_working_days_excludes_weekends(self):
        from datetime import date
        from kn_ops.jobclean import working_days_between
        self.assertEqual(working_days_between(date(2026, 12, 7), date(2026, 12, 16)), 7)
        self.assertEqual(working_days_between(date(2026, 12, 7), date(2026, 12, 17)), 8)

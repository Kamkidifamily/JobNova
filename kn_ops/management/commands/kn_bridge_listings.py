from django.apps import apps
from django.core.management.base import BaseCommand

from kn_ops.bridge import bridge_all, job_model


class Command(BaseCommand):
    help = "Copy openings found on saved job sites into the main job list (Overview / Discover jobs)."

    def handle(self, *a, **o):
        if not apps.is_installed("jobsites"):
            self.stdout.write("jobsites not installed - nothing to do"); return
        M = job_model()
        if M is None:
            self.stdout.write(self.style.ERROR("Could not find the main job model. Set KN_JOB_MODEL = 'app.Model' in settings."))
            return
        self.stdout.write("Main job list: %s.%s" % (M._meta.app_label, M.__name__))
        M, ok, bad = bridge_all()
        self.stdout.write(self.style.SUCCESS("Added/updated %d openings%s" % (ok, (", %d skipped (see warnings)" % bad) if bad else "")))
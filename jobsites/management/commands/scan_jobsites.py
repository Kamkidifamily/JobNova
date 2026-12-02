from django.core.management.base import BaseCommand

from jobsites.models import JobSite
from jobsites.scanner import scan_site


class Command(BaseCommand):
    help = "Check every saved job site and pull in new openings."

    def handle(self, *args, **opts):
        total = 0
        for site in JobSite.objects.all():
            new = scan_site(site)
            total += new
            self.stdout.write("%-35s %s" % (site.name[:35], site.last_status))
        self.stdout.write(self.style.SUCCESS("Done. %d new openings." % total))
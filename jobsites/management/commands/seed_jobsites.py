from django.core.management.base import BaseCommand

from jobsites.models import COLORS, DEFAULT_GROUPS, Category, JobSite

SITES = [
    ("BrighterMonday Kenya", "https://www.brightermonday.co.ke/jobs", "Kenya"),
    ("MyJobMag Kenya", "https://www.myjobmag.co.ke/", "Kenya"),
    ("Fuzu Kenya", "https://www.fuzu.com/kenya/jobs", "Kenya"),
    ("Career Point Kenya", "https://www.careerpointkenya.co.ke/", "Kenya"),
    ("JobWeb Kenya", "https://www.jobwebkenya.com/", "Kenya"),
    ("Public Service Commission", "https://www.publicservice.go.ke/", "Government"),
    ("ReliefWeb Jobs - Kenya", "https://reliefweb.int/jobs?country=131", "NGO / UN"),
    ("UN Careers", "https://careers.un.org/", "NGO / UN"),
    ("We Work Remotely", "https://weworkremotely.com/", "Remote"),
    ("Remote OK", "https://remoteok.com/", "Remote"),
]
OLD = {"kenya": "Kenya", "africa": "Africa", "global": "Global", "remote": "Remote", "ngo": "NGO / UN",
       "government": "Government", "company": "Company careers", "other": "Other"}


class Command(BaseCommand):
    help = "Create default categories and shared job sites (safe to run more than once)."

    def handle(self, *args, **opts):
        groups = {}
        for i, name in enumerate(DEFAULT_GROUPS):
            groups[name], _ = Category.objects.get_or_create(owner=None, name=name,
                                                             defaults={"color": COLORS[i % len(COLORS)]})
        added = 0
        for name, url, g in SITES:
            site, created = JobSite.objects.get_or_create(
                url=url, owner=None, defaults={"name": name, "is_global": True, "group": groups[g]})
            added += created
        moved = 0
        for site in JobSite.objects.filter(group__isnull=True):
            site.group = groups.get(OLD.get(site.category, "Other"))
            site.save(update_fields=["group"])
            moved += 1
        self.stdout.write(self.style.SUCCESS(
            "%d categories ready, %d shared sites added, %d sites categorised." % (len(groups), added, moved)))
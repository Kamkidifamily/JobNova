from django.core.management.base import BaseCommand

from jobs.models import JobSource


SOURCES = [
    ("BrighterMonday Kenya", "https://www.brightermonday.co.ke/jobs", "Kenya", "link", ""),
    ("MyJobMag Kenya", "https://www.myjobmag.co.ke/", "Kenya", "link", ""),
    ("Fuzu Kenya", "https://www.fuzu.com/kenya/jobs", "Kenya", "link", ""),
    ("Career Point Kenya", "https://www.careerpointkenya.co.ke/", "Kenya", "link", ""),
    ("JobWeb Kenya", "https://www.jobwebkenya.com/", "Kenya", "link", ""),
    ("Public Service Commission Kenya", "https://www.publicservice.go.ke/", "Kenya", "link", ""),
    ("LinkedIn Jobs", "https://www.linkedin.com/jobs/", "Global", "link", ""),
    ("Indeed", "https://www.indeed.com/worldwide", "Global", "link", ""),
    ("Wellfound", "https://wellfound.com/jobs", "Startup", "link", ""),
    ("We Work Remotely", "https://weworkremotely.com/", "Remote", "link", ""),
    ("Remote OK", "https://remoteok.com/", "Remote", "api", "https://remoteok.com/api"),
    ("Remotive", "https://remotive.com/remote-jobs", "Remote", "api", "https://remotive.com/api/remote-jobs"),
    ("Arbeitnow", "https://www.arbeitnow.com/", "Remote", "api", "https://www.arbeitnow.com/api/job-board-api"),
    ("ReliefWeb Jobs", "https://reliefweb.int/jobs", "International organizations", "link", ""),
    ("UN Careers", "https://careers.un.org/", "International organizations", "link", ""),
]


class Command(BaseCommand):
    help = "Create or refresh the public job-source directory without creating demo users or jobs."

    def handle(self, *args, **options):
        created = 0
        for name, url, market, source_type, api_url in SOURCES:
            _, was_created = JobSource.objects.update_or_create(
                name=name,
                defaults={"url": url, "market": market, "source_type": source_type,
                          "api_url": api_url, "is_active": True},
            )
            created += int(was_created)
        self.stdout.write(self.style.SUCCESS(f"{len(SOURCES)} sources ready ({created} added)."))

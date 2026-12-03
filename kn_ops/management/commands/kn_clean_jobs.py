from django.core.management.base import BaseCommand

from kn_ops.jobclean import clean


class Command(BaseCommand):
    help = "Remove link-only 'jobs' and jobs whose deadline has passed. Use --dry-run to preview."

    def add_arguments(self, p):
        p.add_argument("--dry-run", action="store_true")

    def handle(self, *a, **o):
        r = clean(dry=o["dry_run"])
        word = "Would remove" if o["dry_run"] else "Removed"
        self.stdout.write(self.style.SUCCESS(
            "%s %d link-only listings and %d expired jobs; %d expired jobs hidden; %d kept because they are in someone's pipeline."
            % (word, r["junk"], r["expired_deleted"], r["expired_hidden"], r["kept_in_pipelines"])))

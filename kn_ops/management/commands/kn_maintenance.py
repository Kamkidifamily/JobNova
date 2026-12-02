from django.core.management.base import BaseCommand

from kn_ops.models import OpsEvent, OpsSettings


class Command(BaseCommand):
    help = "Turn maintenance mode on or off:  kn_maintenance on \"message\"  |  kn_maintenance off"

    def add_arguments(self, p):
        p.add_argument("state", choices=["on", "off"])
        p.add_argument("message", nargs="?", default="")

    def handle(self, *a, **o):
        s = OpsSettings.objects.get_or_create(pk=1)[0]
        s.maintenance = o["state"] == "on"
        if o["message"]:
            s.maintenance_message = o["message"][:300]
        s.updated_by = "command line"
        s.save()
        OpsEvent.record("admin", "Maintenance mode turned %s (command line)" % o["state"].upper())
        self.stdout.write(self.style.SUCCESS("Maintenance mode %s" % o["state"].upper()))
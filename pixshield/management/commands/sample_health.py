from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError
from django.utils import timezone
from pixshield.health import database_probe
from pixshield.models import HealthSample

class Command(BaseCommand):
    help="Record one operational database probe; schedule externally."
    def handle(self,*args,**options):
        healthy,latency=database_probe()
        try:
            HealthSample.objects.create(observed_at=timezone.now(),healthy=healthy,latency_ms=latency)
        except DatabaseError:
            raise CommandError("Unable to persist health sample; external monitoring required.") from None
        if not healthy:
            raise CommandError("Database probe failed.")
        self.stdout.write("Health sample recorded")

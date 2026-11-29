from datetime import timedelta
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from pixshield.models import HealthSample, SecurityEvent

class Command(BaseCommand):
    help="Preview or explicitly purge expired operational samples and security event buckets."
    def add_arguments(self,parser):
        parser.add_argument("--health-days",type=int,default=30)
        parser.add_argument("--security-days",type=int,default=180)
        parser.add_argument("--apply",action="store_true")
    def handle(self,*args,**options):
        health,security=options["health_days"],options["security_days"]
        if not 7<=health<=3650 or not 90<=security<=3650:
            raise CommandError("Retention must be 7–3650 health days and 90–3650 security days.")
        now=timezone.now()
        samples=HealthSample.objects.filter(observed_at__lt=now-timedelta(days=health))
        events=SecurityEvent.objects.filter(bucket__lt=now-timedelta(days=security))
        with transaction.atomic():
            if options["apply"]:
                a,_=samples.delete()
                b,_=events.delete()
                mode="DELETED"
            else:
                a,b=samples.count(),events.count()
                mode="PREVIEW"
        self.stdout.write(f"{mode}: health_samples={a} security_event_buckets={b}")

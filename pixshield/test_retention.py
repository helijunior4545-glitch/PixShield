from datetime import timedelta
from io import StringIO
from uuid import uuid4
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone
from .models import HealthSample, SecurityEvent, Organization

class RetentionTests(TestCase):
    def setUp(self):
        self.org=Organization.objects.create(name="Retention")
        now=timezone.now()
        for days in (1,31,181):
            HealthSample.objects.create(observed_at=now-timedelta(days=days),healthy=True,latency_ms=1)
            SecurityEvent.objects.create(organization=self.org,credential_id=uuid4(),kind="test",severity="info",bucket=now-timedelta(days=days))
    def test_preview(self):
        out=StringIO()
        call_command("purge_operational_data",stdout=out)
        self.assertIn("PREVIEW: health_samples=2 security_event_buckets=1",out.getvalue())
        self.assertEqual(HealthSample.objects.count(),3)
        self.assertEqual(SecurityEvent.objects.count(),3)
    def test_apply(self):
        call_command("purge_operational_data",apply=True)
        self.assertEqual(HealthSample.objects.count(),1)
        self.assertEqual(SecurityEvent.objects.count(),2)
        self.assertTrue(Organization.objects.filter(pk=self.org.pk).exists())
    def test_idempotent(self):
        call_command("purge_operational_data",apply=True)
        out=StringIO()
        call_command("purge_operational_data",apply=True,stdout=out)
        self.assertIn("health_samples=0 security_event_buckets=0",out.getvalue())
    def test_invalid(self):
        for options in ({"health_days":0},{"security_days":89},{"health_days":3651}):
            with self.assertRaises(CommandError):
                call_command("purge_operational_data",apply=True,**options)
        self.assertEqual(HealthSample.objects.count(),3)
    def test_custom(self):
        call_command("purge_operational_data",health_days=180,security_days=365,apply=True)
        self.assertEqual(HealthSample.objects.count(),2)
        self.assertEqual(SecurityEvent.objects.count(),3)

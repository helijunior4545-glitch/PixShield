from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone
from .models import HealthSample
from .health_history import history_summary

class HistoryTests(TestCase):
    def test_empty(self):
        self.assertIsNone(history_summary()["observed_success_pct"])
    def test_aggregate(self):
        for healthy,ms in [(True,10),(True,20),(False,100)]:
            HealthSample.objects.create(observed_at=timezone.now(),healthy=healthy,latency_ms=ms)
        HealthSample.objects.create(observed_at=timezone.now()-timedelta(days=2),healthy=True,latency_ms=1000)
        result=history_summary()
        self.assertEqual(result["total"],3)
        self.assertEqual(result["average_ms"],15)
        self.assertEqual(result["observed_success_pct"],66.67)
    def test_limit(self):
        HealthSample.objects.bulk_create([HealthSample(observed_at=timezone.now(),healthy=True,latency_ms=1) for _ in range(101)])
        self.assertEqual(len(history_summary()["samples"]),100)
        self.assertEqual(history_summary()["total"],101)
    def test_guest(self):
        self.assertEqual(self.client.get("/api/operations/history/").status_code,403)
    def test_staff(self):
        self.client.force_login(get_user_model().objects.create_user(username="ops",is_staff=True))
        response=self.client.get("/api/operations/history/")
        self.assertEqual(response.status_code,200)
        self.assertIn("no-store",response["Cache-Control"])
    def test_command(self):
        with patch("pixshield.management.commands.sample_health.database_probe",return_value=(True,2)):
            call_command("sample_health")
        self.assertEqual(HealthSample.objects.get().latency_ms,2)
    def test_failed_probe(self):
        with patch("pixshield.management.commands.sample_health.database_probe",return_value=(False,2)):
            with self.assertRaises(CommandError):
                call_command("sample_health")
        self.assertFalse(HealthSample.objects.get().healthy)

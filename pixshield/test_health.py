from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase

class HealthTests(TestCase):
    def test_live(self):
        with patch("pixshield.health.database_probe",side_effect=AssertionError):
            self.assertEqual(self.client.get("/health/live/").json(),{"status":"alive"})
    def test_ready(self):
        self.assertEqual(self.client.get("/health/ready/").json(),{"status":"ready"})
    def test_unavailable(self):
        with patch("pixshield.health.database_probe",return_value=(False,12)):
            response=self.client.get("/health/ready/")
            self.assertEqual(response.status_code,503)
            self.assertEqual(response.json(),{"status":"unavailable"})
    def test_no_cache(self):
        self.assertIn("no-store",self.client.get("/health/live/")["Cache-Control"])
    def test_method(self):
        self.assertEqual(self.client.post("/health/live/").status_code,405)
    def test_guest(self):
        self.assertEqual(self.client.get("/operations/").status_code,403)
    def test_regular_user(self):
        self.client.force_login(get_user_model().objects.create_user(username="regular"))
        self.assertEqual(self.client.get("/operations/").status_code,403)
    def test_staff(self):
        self.client.force_login(get_user_model().objects.create_user(username="staff",is_staff=True))
        self.assertContains(self.client.get("/operations/"),"Operational Health Center")
    def test_probe_failure(self):
        from django.db import DatabaseError
        from .health import database_probe
        with patch("pixshield.health.connection.cursor",side_effect=DatabaseError("private detail")):
            self.assertFalse(database_probe()[0])

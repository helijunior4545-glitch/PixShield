from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from .models import Organization,Membership,Investigation,Alert,AuditEvent
from .intelligence import investigate
class AnalyticsTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="analytics")
        self.a=Organization.objects.create(name="Analytics A")
        self.b=Organization.objects.create(name="Analytics B")
        Membership.objects.create(user=self.u,organization=self.a,role="viewer")
        self.client.force_login(self.u)
        self.url=f"/api/organizations/{self.a.pk}/analytics/"
    def row(self,org=None):
        return Investigation.objects.create(organization=org or self.a,creator=self.u,evidence=investigate(message="urgente"))
    def test_distribution(self):
        self.row();self.row(self.b)
        d=self.client.get(self.url).json()
        self.assertEqual(d["distribution"],{"zero":0,"review":1,"high":0})
    def test_period(self):
        row=self.row()
        Investigation.objects.filter(pk=row.pk).update(created_at=timezone.now()-timedelta(days=10))
        self.assertEqual(self.client.get(self.url+"?days=7").json()["investigations"],0)
    def test_alerts(self):
        Alert.objects.create(investigation=self.row(),status="resolved")
        self.assertEqual(self.client.get(self.url).json()["alerts"]["resolved_share"],1)
    def test_automation(self):
        AuditEvent.objects.create(organization=self.a,actor=self.u,action="alert.auto_create",target="test")
        self.assertEqual(self.client.get(self.url).json()["automation"]["created"],1)
    def test_foreign(self):
        self.assertEqual(self.client.get(f"/api/organizations/{self.b.pk}/analytics/").status_code,404)
    def test_export(self):
        self.assertIn("attachment",self.client.get(self.url+"?download=1")["Content-Disposition"])
    def test_invalid(self):
        self.assertEqual(self.client.get(self.url+"?days=999").status_code,400)
    def test_page(self):
        self.assertContains(self.client.get("/analytics/"),"Analytics A")
        self.assertNotContains(self.client.get("/analytics/"),"Analytics B")

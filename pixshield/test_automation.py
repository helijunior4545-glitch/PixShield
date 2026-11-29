from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,AutomationPolicy,AuditEvent
class AutomationTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="automation")
        self.a=Organization.objects.create(name="Visible policy")
        self.b=Organization.objects.create(name="Hidden policy")
        self.m=Membership.objects.create(user=self.u,organization=self.a,role="owner")
        self.client.force_login(self.u)
        self.base=f"/api/organizations/{self.a.pk}/"
    def test_page(self):
        r=self.client.get("/automation/")
        self.assertContains(r,"Visible policy")
        self.assertNotContains(r,"Hidden policy")
        self.assertIn("no-store",r["Cache-Control"])
    def test_sla(self):
        AutomationPolicy.objects.create(organization=self.a,sla_hours=12)
        self.assertEqual(self.client.get(self.base+"operational-policy/").json(),{"sla_hours":12})
    def test_foreign(self):
        self.assertEqual(self.client.get(f"/api/organizations/{self.b.pk}/operational-policy/").status_code,404)
    def test_decisions(self):
        for org in (self.a,self.b):
            AuditEvent.objects.create(organization=org,actor=self.u,action="policy.update",target=str(org.pk))
        self.assertEqual(len(self.client.get(self.base+"decisions/").json()["events"]),1)
    def test_viewer(self):
        self.m.role="viewer";self.m.save()
        self.assertNotContains(self.client.get("/automation/"),"Visible policy")
        self.assertEqual(self.client.get(self.base+"decisions/").status_code,404)
        self.assertEqual(self.client.get(self.base+"operational-policy/").status_code,200)

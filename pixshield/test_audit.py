from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization, Membership, AuditEvent
class AuditTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="owner")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(user=self.u,organization=self.org,role="owner")
        self.client.force_login(self.u)
        self.base=f"/api/organizations/{self.org.pk}/"
    def test_investigation_audit(self):
        self.assertEqual(self.client.post(self.base+"investigations/",{"message":"urgente"},content_type="application/json").status_code,201)
        self.assertEqual(self.client.get(self.base+"audit/").json()["events"][0]["action"],"investigation.create")
    def test_case_audit(self):
        self.assertEqual(self.client.post(self.base+"cases/",{"title":"Test"},content_type="application/json").status_code,201)
        self.assertEqual(AuditEvent.objects.get().action,"case.create")
    def test_viewer_denied(self):
        Membership.objects.filter(user=self.u).update(role="viewer")
        self.assertEqual(self.client.get(self.base+"audit/").status_code,403)
    def test_foreign_denied(self):
        other=Organization.objects.create(name="B")
        self.assertEqual(self.client.get(f"/api/organizations/{other.pk}/audit/").status_code,404)

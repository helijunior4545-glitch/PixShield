from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership

class DisputeWorkspaceTests(TestCase):
    def test_anonymous(self):
        r=self.client.get("/dispute-workspace/")
        self.assertEqual(r.status_code,200)
        self.assertNotContains(r,'id="d-org"')
        self.assertIn("no-store",r["Cache-Control"])
    def test_membership_scope(self):
        user=get_user_model().objects.create_user(username="verification-ui")
        own=Organization.objects.create(name="OwnVerificationOrg")
        Organization.objects.create(name="ForeignVerificationOrg")
        Membership.objects.create(organization=own,user=user,role="viewer")
        self.client.force_login(user)
        r=self.client.get("/dispute-workspace/")
        self.assertContains(r,"OwnVerificationOrg")
        self.assertNotContains(r,"ForeignVerificationOrg")
        self.assertContains(r,'id="d-dispute"')
        self.assertIn("frame-ancestors 'none'",r["Content-Security-Policy"])
    def test_post_rejected(self):
        self.assertEqual(self.client.post("/dispute-workspace/").status_code,405)

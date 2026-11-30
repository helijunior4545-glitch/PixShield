from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership

class ContradictionWorkspaceTests(TestCase):
    def test_anonymous(self):
        r=self.client.get("/contradiction-workspace/")
        self.assertEqual(r.status_code,200)
        self.assertNotContains(r,'id="c-org"')
        self.assertIn("no-store",r["Cache-Control"])
    def test_membership_scope(self):
        u=get_user_model().objects.create_user(username="contradiction")
        a=Organization.objects.create(name="Visible organization")
        Organization.objects.create(name="Hidden organization")
        Membership.objects.create(organization=a,user=u,role="owner")
        self.client.force_login(u)
        r=self.client.get("/contradiction-workspace/")
        self.assertContains(r,"Visible organization")
        self.assertNotContains(r,"Hidden organization")
        self.assertContains(r,"contradiction_workspace.js")
        self.assertIn("frame-ancestors 'none'",r["Content-Security-Policy"])
    def test_read_only(self):
        self.assertEqual(self.client.post("/contradiction-workspace/",{}).status_code,405)

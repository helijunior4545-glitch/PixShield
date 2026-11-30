from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership

class CommercialWorkspaceTests(TestCase):
    def test_anonymous(self):
        response=self.client.get("/commercial/")
        self.assertEqual(response.status_code,200)
        self.assertNotContains(response,'id="commercial-org"')
    def test_memberships(self):
        user=get_user_model().objects.create_user(username="commercial-ui")
        org=Organization.objects.create(name="VisibleCompany")
        Organization.objects.create(name="HiddenCompany")
        Membership.objects.create(user=user,organization=org,role="viewer")
        self.client.force_login(user)
        response=self.client.get("/commercial/")
        self.assertContains(response,"VisibleCompany")
        self.assertNotContains(response,"HiddenCompany")
        for key in ("lifecycle","timeline","trust","relationships","reconciliation","declarations"):
            self.assertContains(response,'id="commercial-'+key+'"')
    def test_security_headers(self):
        response=self.client.get("/commercial/")
        self.assertIn("no-store",response["Cache-Control"])
        self.assertIn("frame-ancestors 'none'",response["Content-Security-Policy"])

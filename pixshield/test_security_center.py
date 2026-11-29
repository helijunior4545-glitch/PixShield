from django.contrib.auth import get_user_model
from django.test import TestCase
from .models import Organization, Membership

class SecurityCenterTests(TestCase):
    def test_guest(self):
        response=self.client.get("/security/")
        self.assertEqual(response.status_code,200)
        self.assertContains(response,"Security Command Center")
        self.assertIn("no-store",response["Cache-Control"])

    def test_owner_scope(self):
        user=get_user_model().objects.create_user(username="center-owner")
        self.client.force_login(user)
        for name,role in [("Owned Security Org","owner"),("Viewer Security Org","viewer")]:
            org=Organization.objects.create(name=name)
            Membership.objects.create(organization=org,user=user,role=role)
        response=self.client.get("/security/")
        self.assertContains(response,"Owned Security Org")
        self.assertNotContains(response,"Viewer Security Org")

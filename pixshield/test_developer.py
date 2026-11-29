from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Membership,Organization,IntegrationKey

class DeveloperPortalTests(TestCase):
    def test_guest_requires_membership(self):
        response=self.client.get("/developer/")
        self.assertEqual(response.status_code,200)
        self.assertContains(response,"Acessar workspace")
        self.assertNotContains(response,"id=\"keyForm\"")

    def test_owner_sees_only_owned_organizations(self):
        user=get_user_model().objects.create_user(username="portal-owner")
        owned=Organization.objects.create(name="Visible owner organization")
        foreign=Organization.objects.create(name="Not a member organization")
        viewer=Organization.objects.create(name="Viewer only organization")
        Membership.objects.create(user=user,organization=owned,role="owner")
        Membership.objects.create(user=user,organization=viewer,role="viewer")
        self.client.force_login(user)
        response=self.client.get("/developer/")
        self.assertContains(response,"Visible owner organization")
        self.assertNotContains(response,"Not a member organization")
        self.assertNotContains(response,"Viewer only organization")
        self.assertIn("no-store",response["Cache-Control"])
        self.assertIn("csrftoken",response.cookies)

    def test_credential_creation_uses_organization(self):
        user=get_user_model().objects.create_user(username="portal-create")
        org=Organization.objects.create(name="Organization")
        Membership.objects.create(user=user,organization=org,role="owner")
        self.client.force_login(user)
        response=self.client.post(f"/api/organizations/{org.pk}/credentials/",{"label":"Portal integration"},content_type="application/json")
        self.assertEqual(response.status_code,201)
        self.assertEqual(IntegrationKey.objects.get().organization_id,org.pk)
        self.assertNotIn(response.json()["token"],self.client.get(f"/api/organizations/{org.pk}/credentials/").content.decode())

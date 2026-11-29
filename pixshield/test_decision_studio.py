from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership
class DecisionStudioTests(TestCase):
    def test_guest(self):
        self.assertContains(self.client.get("/decisions/"),"Acessar workspace")
    def test_scope(self):
        u=get_user_model().objects.create_user(username="decision-studio")
        a=Organization.objects.create(name="Visible tenant")
        Organization.objects.create(name="Hidden tenant")
        Membership.objects.create(organization=a,user=u,role="viewer")
        self.client.force_login(u)
        r=self.client.get("/decisions/")
        self.assertContains(r,"Visible tenant")
        self.assertNotContains(r,"Hidden tenant")
        self.assertIn("no-store",r["Cache-Control"])

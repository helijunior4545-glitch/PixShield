from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership
class IncidentStudioTests(TestCase):
    def test_guest(self):
        self.assertContains(self.client.get("/incidents/"),"Acessar workspace")
    def test_scope(self):
        u=get_user_model().objects.create_user(username="studio")
        a=Organization.objects.create(name="Visible org")
        Organization.objects.create(name="Hidden org")
        Membership.objects.create(user=u,organization=a,role="viewer")
        self.client.force_login(u)
        r=self.client.get("/incidents/")
        self.assertContains(r,"Visible org")
        self.assertNotContains(r,"Hidden org")
        self.assertIn("no-store",r["Cache-Control"])

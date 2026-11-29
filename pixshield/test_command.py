from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership
class CommandTests(TestCase):
    def test_anonymous(self):
        self.assertContains(self.client.get("/command/"),"Acessar workspace")
    def test_scoped_options(self):
        u=get_user_model().objects.create_user(username="command")
        a=Organization.objects.create(name="Visible org")
        b=Organization.objects.create(name="Hidden org")
        Membership.objects.create(user=u,organization=a,role="viewer")
        self.client.force_login(u)
        r=self.client.get("/command/")
        self.assertContains(r,"Visible org")
        self.assertNotContains(r,"Hidden org")
        self.assertIn("no-store",r["Cache-Control"])

from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership
class SOCTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="soc")
        self.a=Organization.objects.create(name="SOC visible")
        self.b=Organization.objects.create(name="SOC hidden")
        self.m=Membership.objects.create(user=self.u,organization=self.a,role="analyst")
        self.client.force_login(self.u)
    def test_page(self):
        r=self.client.get("/soc/")
        self.assertContains(r,"SOC visible")
        self.assertNotContains(r,"SOC hidden")
        self.assertIn("no-store",r["Cache-Control"])
    def test_assignees(self):
        self.assertEqual(self.client.get(f"/api/organizations/{self.a.pk}/assignees/").json()["assignees"][0]["user_id"],self.u.pk)
    def test_foreign(self):
        self.assertEqual(self.client.get(f"/api/organizations/{self.b.pk}/assignees/").status_code,404)
    def test_viewer(self):
        self.m.role="viewer";self.m.save()
        self.assertEqual(self.client.get(f"/api/organizations/{self.a.pk}/assignees/").status_code,404)

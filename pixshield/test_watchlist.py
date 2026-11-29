from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,ThreatIndicator
class WatchlistTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="watch")
        self.a=Organization.objects.create(name="Watch A")
        self.b=Organization.objects.create(name="Watch B")
        self.m=Membership.objects.create(user=self.u,organization=self.a,role="analyst")
        self.client.force_login(self.u)
        self.url=f"/api/organizations/{self.a.pk}/indicator-import/"
    def post(self,domains):
        return self.client.post(self.url,{"domains":domains,"source":"Synthetic"},content_type="application/json")
    def test_import(self):
        self.assertEqual(self.post(["example.invalid","EXAMPLE.invalid","other.invalid"]).json(),{"created":2,"skipped":0,"duplicates":1})
    def test_preserve(self):
        self.post(["example.invalid"])
        ThreatIndicator.objects.update(active=False)
        self.assertEqual(self.post(["example.invalid"]).json()["skipped"],1)
        self.assertFalse(ThreatIndicator.objects.get().active)
    def test_atomic_validation(self):
        self.assertEqual(self.post(["example.invalid","https://bad.invalid"]).status_code,400)
        self.assertFalse(ThreatIndicator.objects.exists())
    def test_viewer(self):
        self.m.role="viewer";self.m.save()
        self.assertEqual(self.post(["example.invalid"]).status_code,403)
    def test_foreign(self):
        self.url=f"/api/organizations/{self.b.pk}/indicator-import/"
        self.assertEqual(self.post(["example.invalid"]).status_code,404)
    def test_page(self):
        r=self.client.get("/watchlist/")
        self.assertContains(r,"Watch A")
        self.assertNotContains(r,"Watch B")

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import Organization,Membership,ThreatIndicator
from .intelligence import digest
class ThreatTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="threat")
        self.a=Organization.objects.create(name="A")
        self.b=Organization.objects.create(name="B")
        self.m=Membership.objects.create(user=self.u,organization=self.a,role="owner")
        self.client.force_login(self.u)
        self.base=f"/api/organizations/{self.a.pk}/"
    def register(self):
        return self.client.post(self.base+"indicators/",{"domain":"EXAMPLE.invalid.","source":"Synthetic analyst report"},content_type="application/json")
    def investigate(self,url="https://example.invalid"):
        return self.client.post(self.base+"investigations/",{"url":url},content_type="application/json").json()["evidence"]
    def test_match(self):
        self.assertEqual(self.register().status_code,201)
        e=self.investigate()
        self.assertEqual(len(e["report"]["watchlist_matches"]),1)
        self.assertEqual(e["sha256"],digest(e["report"]))
        self.assertEqual(e["report"]["score"],0)
    def test_exact(self):
        self.register()
        self.assertNotIn("watchlist_matches",self.investigate("https://sub.example.invalid")["report"])
    def test_expiry(self):
        self.register()
        ThreatIndicator.objects.update(expires_at=timezone.now())
        self.assertNotIn("watchlist_matches",self.investigate()["report"])
    def test_deactivate(self):
        ident=self.register().json()["id"]
        self.client.patch(self.base+"indicators/"+ident+"/",{"active":False},content_type="application/json")
        self.assertNotIn("watchlist_matches",self.investigate()["report"])
    def test_foreign(self):
        self.register()
        Membership.objects.create(user=self.u,organization=self.b,role="analyst")
        self.base=f"/api/organizations/{self.b.pk}/"
        self.assertNotIn("watchlist_matches",self.investigate()["report"])
    def test_viewer(self):
        self.m.role="viewer";self.m.save()
        self.assertEqual(self.register().status_code,403)
    def test_invalid(self):
        self.assertEqual(self.client.post(self.base+"indicators/",{"domain":"https://example.invalid","source":"test"},content_type="application/json").status_code,400)

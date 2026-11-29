from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization, Membership, Investigation
from .intelligence import investigate
class BehaviorTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="behavior")
        self.a=Organization.objects.create(name="A")
        self.b=Organization.objects.create(name="B")
        Membership.objects.create(user=self.u,organization=self.a,role="viewer")
        self.client.force_login(self.u)
        self.url=f"/api/organizations/{self.a.pk}/behavior/"
        for org in (self.a,self.a,self.b):
            Investigation.objects.create(organization=org,creator=self.u,evidence=investigate(message="urgente"))
    def test_isolation(self):
        self.assertEqual(self.client.get(self.url).json()["window"],2)
    def test_indicators(self):
        self.assertEqual(self.client.get(self.url).json()["indicators"][0]["count"],2)
    def test_repeated(self):
        self.assertEqual(self.client.get(self.url).json()["repeated_inputs"][0]["count"],2)
    def test_timeline(self):
        self.assertEqual(sum(x["total"] for x in self.client.get(self.url).json()["timeline"]),2)
    def test_foreign(self):
        self.assertEqual(self.client.get(f"/api/organizations/{self.b.pk}/behavior/").status_code,404)
    def test_anonymous(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code,401)
    def test_cache(self):
        self.assertEqual(self.client.get(self.url)["Cache-Control"],"no-store")

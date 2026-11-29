from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,Investigation
from .intelligence import investigate
class NetworkTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="network")
        self.a=Organization.objects.create(name="A")
        self.b=Organization.objects.create(name="B")
        Membership.objects.create(user=self.u,organization=self.a,role="viewer")
        self.client.force_login(self.u)
        self.url=f"/api/organizations/{self.a.pk}/network/"
    def row(self,msg,org=None):
        return Investigation.objects.create(organization=org or self.a,creator=self.u,evidence=investigate(message=msg))
    def test_repeat(self):
        self.row("urgente");self.row("urgente")
        d=self.client.get(self.url).json()
        self.assertEqual(d["clusters"][0]["count"],2)
        self.assertEqual(len(d["edges"]),4)
    def test_generic(self):
        self.row("urgente");self.row("urgente agora mesmo")
        self.assertEqual(self.client.get(self.url).json()["clusters"],[])
    def test_isolation(self):
        self.row("urgente",self.b)
        self.assertEqual(self.client.get(self.url).json()["window"],0)
    def test_foreign(self):
        self.assertEqual(self.client.get(f"/api/organizations/{self.b.pk}/network/").status_code,404)
    def test_anonymous(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code,401)
    def test_page(self):
        self.assertContains(self.client.get("/network/"),"Fraud Network Intelligence")

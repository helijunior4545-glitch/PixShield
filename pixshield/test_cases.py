from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization, Membership, Investigation, Case
from .intelligence import investigate
class CaseTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="a")
        self.a=Organization.objects.create(name="A")
        self.b=Organization.objects.create(name="B")
        Membership.objects.create(user=self.u,organization=self.a,role="analyst")
        self.client.force_login(self.u)
        self.url=f"/api/organizations/{self.a.pk}/cases/"
        self.inv=Investigation.objects.create(organization=self.a,creator=self.u,evidence=investigate(message="urgente"))
        self.foreign=Investigation.objects.create(organization=self.b,creator=self.u,evidence=investigate(message="urgente"))
    def create(self,ids):
        return self.client.post(self.url,{"title":"Case","investigations":ids},content_type="application/json")
    def test_graph(self):
        response=self.create([str(self.inv.pk)])
        self.assertEqual(response.status_code,201)
        graph=self.client.get(self.url+response.json()["id"]+"/").json()["graph"]
        self.assertEqual(len(graph["edges"]),1)
    def test_foreign_evidence_rollback(self):
        self.assertEqual(self.create([str(self.foreign.pk)]).status_code,400)
        self.assertEqual(Case.objects.count(),0)
    def test_foreign_case(self):
        case=Case.objects.create(organization=self.b,title="Hidden")
        self.assertEqual(self.client.get(self.url+str(case.pk)+"/").status_code,404)
    def test_viewer(self):
        Membership.objects.filter(user=self.u).update(role="viewer")
        self.assertEqual(self.create([]).status_code,403)
    def test_transition(self):
        case=self.create([]).json()["id"]
        self.assertEqual(self.client.patch(self.url+case+"/",{"status":"closed"},content_type="application/json").json()["status"],"closed")
    def test_bad_uuid(self):
        self.assertEqual(self.create(["invalid"]).status_code,400)
        self.assertEqual(Case.objects.count(),0)
    def test_list(self):
        self.create([])
        Case.objects.create(organization=self.b,title="Hidden")
        self.assertEqual(len(self.client.get(self.url).json()["cases"]),1)

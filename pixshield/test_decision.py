from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,Investigation,Decision
from .intelligence import investigate
class DecisionTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="decision")
        self.a=Organization.objects.create(name="A")
        self.m=Membership.objects.create(organization=self.a,user=self.u,role="owner")
        self.row=Investigation.objects.create(organization=self.a,creator=self.u,evidence=investigate(message="urgente"))
        self.client.force_login(self.u)
        self.url=f"/api/organizations/{self.a.pk}/decision-records/"
    def post(self,**kwargs):
        return self.client.post(self.url,{"investigation_id":str(self.row.pk),**kwargs},content_type="application/json")
    def test_preview(self):
        self.assertEqual(self.post(threshold=1).json()["recommendation"],"escalate")
        self.assertEqual(Decision.objects.count(),0)
    def test_record(self):
        r=self.post(mode="record",outcome="escalate",reason="Human review")
        self.assertEqual(r.status_code,201)
        self.assertTrue(r.json()["snapshot"]["override"])
        self.assertEqual(Decision.objects.count(),1)
    def test_reason(self):
        self.assertEqual(self.post(mode="record",outcome="review").status_code,400)
    def test_invalid(self):
        self.assertEqual(self.post(threshold=True).status_code,400)
    def test_viewer(self):
        self.m.role="viewer";self.m.save()
        self.assertEqual(self.post().status_code,403)
    def test_foreign(self):
        self.row.organization=Organization.objects.create(name="B");self.row.save()
        self.assertEqual(self.post().status_code,404)
    def test_history(self):
        self.post(mode="record",outcome="review",reason="Review")
        self.assertEqual(len(self.client.get(self.url).json()["decisions"]),1)

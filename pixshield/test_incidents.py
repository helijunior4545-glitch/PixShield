from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,Case,Incident
class IncidentTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="incident")
        self.a=Organization.objects.create(name="A")
        self.b=Organization.objects.create(name="B")
        self.m=Membership.objects.create(organization=self.a,user=self.u,role="owner")
        self.case=Case.objects.create(organization=self.a,title="Case")
        self.client.force_login(self.u)
        self.url=f"/api/organizations/{self.a.pk}/incidents/"
    def create(self,case=None):
        return self.client.post(self.url,{"case_id":str((case or self.case).pk)},content_type="application/json")
    def patch(self,id,data):
        return self.client.patch(self.url+id+"/",data,content_type="application/json")
    def test_create(self):
        r=self.create();self.assertEqual(r.status_code,201);self.assertEqual(len(r.json()["tasks"]),4)
    def test_idempotent(self):
        self.create();self.assertEqual(self.create().status_code,200);self.assertEqual(Incident.objects.count(),1)
    def test_foreign(self):
        self.assertEqual(self.create(Case.objects.create(organization=self.b,title="Foreign")).status_code,404)
    def test_viewer(self):
        self.m.role="viewer";self.m.save();self.assertEqual(self.create().status_code,403)
    def test_close_guard(self):
        d=self.create().json();self.assertEqual(self.patch(d["id"],{"status":"closed"}).status_code,409)
    def test_close(self):
        d=self.create().json()
        for t in d["tasks"]:self.assertEqual(self.patch(d["id"],{"task_id":t["id"],"completed":True}).status_code,200)
        r=self.patch(d["id"],{"status":"closed"});self.assertEqual(r.status_code,200);self.assertIsNotNone(r.json()["duration_seconds"])
        self.assertEqual(self.patch(d["id"],{"status":"responding"}).status_code,409)
    def test_assignee(self):
        d=self.create().json();self.assertEqual(self.patch(d["id"],{"task_id":d["tasks"][0]["id"],"assignee_id":self.u.pk}).status_code,200)
    def test_timeline(self):
        d=self.create().json();self.assertEqual(self.client.get(self.url+d["id"]+"/").json()["timeline"][0]["action"],"incident.create")

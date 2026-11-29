from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,Investigation,Alert,AuditEvent
from .intelligence import investigate
class AlertTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="alert")
        self.a=Organization.objects.create(name="A")
        self.b=Organization.objects.create(name="B")
        self.m=Membership.objects.create(user=self.u,organization=self.a,role="owner")
        self.client.force_login(self.u)
        self.row=Investigation.objects.create(organization=self.a,creator=self.u,evidence=investigate(payload="000201"))
        self.foreign=Investigation.objects.create(organization=self.b,creator=self.u,evidence=investigate(payload="000201"))
        self.url=f"/api/organizations/{self.a.pk}/alerts/"
    def create(self,row=None):
        return self.client.post(self.url,{"investigation":str((row or self.row).pk)},content_type="application/json")
    def test_create_idempotent(self):
        self.assertEqual(self.create().status_code,201)
        self.assertEqual(self.create().status_code,200)
        self.assertEqual(Alert.objects.count(),1)
    def test_foreign(self):
        self.assertEqual(self.create(self.foreign).status_code,404)
    def test_viewer(self):
        self.m.role="viewer";self.m.save()
        self.assertEqual(self.create().status_code,403)
    def test_resolution(self):
        url=self.url+self.create().json()["id"]+"/"
        self.assertEqual(self.client.patch(url,{"status":"resolved"},content_type="application/json").status_code,400)
        self.assertEqual(self.client.patch(url,{"status":"resolved","resolution":"Reviewed"},content_type="application/json").status_code,200)
        self.assertEqual(self.client.patch(url,{"status":"open"},content_type="application/json").status_code,400)
    def test_escalate(self):
        url=self.url+self.create().json()["id"]+"/"
        data=self.client.patch(url,{"escalate":True,"assignee":self.u.pk},content_type="application/json").json()
        self.assertTrue(data["case"])
        self.assertEqual(data["assignee"],self.u.pk)
        self.assertTrue(AuditEvent.objects.filter(action="alert.update").exists())
    def test_invalid_assignee(self):
        url=self.url+self.create().json()["id"]+"/"
        self.assertEqual(self.client.patch(url,{"assignee":999999},content_type="application/json").status_code,400)
    def test_anonymous(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code,401)

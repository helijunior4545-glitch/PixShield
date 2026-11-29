from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import Organization,Membership,IntegrationKey
class IntegrationTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="integration")
        self.a=Organization.objects.create(name="A")
        self.m=Membership.objects.create(organization=self.a,user=self.u,role="owner")
        self.client.force_login(self.u)
        self.url=f"/api/organizations/{self.a.pk}/credentials/"
    def issue(self):
        return self.client.post(self.url,{"label":"Client"},content_type="application/json")
    def analyze(self,token):
        return self.client.post("/api/v1/analyze/",{"message":"urgente"},content_type="application/json",HTTP_AUTHORIZATION="Bearer "+token)
    def test_hash(self):
        d=self.issue().json();self.assertNotEqual(IntegrationKey.objects.get().digest,d["token"]);self.assertNotIn(d["token"],self.client.get(self.url).content.decode())
    def test_analyze(self):
        d=self.issue().json();self.assertEqual(self.analyze(d["token"]).status_code,200);self.assertEqual(IntegrationKey.objects.get().total_requests,1)
    def test_revoke(self):
        d=self.issue().json();self.client.delete(self.url+d["id"]+"/");self.assertEqual(self.analyze(d["token"]).status_code,401)
    def test_limit(self):
        d=self.issue().json();IntegrationKey.objects.update(window_start=timezone.now(),window_count=60);self.assertEqual(self.analyze(d["token"]).status_code,429)
    def test_viewer(self):
        self.m.role="viewer";self.m.save();self.assertEqual(self.issue().status_code,403)
    def test_foreign(self):
        self.assertEqual(self.client.get(f"/api/organizations/{Organization.objects.create(name='B').pk}/credentials/").status_code,404)
    def test_invalid(self):
        self.assertEqual(self.analyze("invalid").status_code,401)

    def test_created_key_org_isolation(self):
        data=self.issue().json()
        self.assertEqual(IntegrationKey.objects.get().organization_id,self.a.pk)
        other=Organization.objects.create(name="Other tenant")
        other_user=get_user_model().objects.create_user(username="other-integration")
        Membership.objects.create(organization=other,user=other_user,role="owner")
        self.client.force_login(other_user)
        self.assertEqual(self.client.get(f"/api/organizations/{other.pk}/credentials/").json()["keys"],[])
        self.assertEqual(self.client.delete(self.url+data["id"]+"/").status_code,404)

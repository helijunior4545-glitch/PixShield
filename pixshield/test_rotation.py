import json
from django.contrib.auth import get_user_model
from django.test import TestCase
from .models import Organization, Membership, IntegrationKey, AuditEvent

class RotationTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="rotation-owner")
        self.org=Organization.objects.create(name="Rotation")
        Membership.objects.create(organization=self.org,user=self.user,role="owner")
        self.client.force_login(self.user)
        self.url=f"/api/organizations/{self.org.pk}/credentials/"
        response=self.post(self.url,{"label":"Synthetic","scope":"analyze_basic"})
        self.assertEqual(response.status_code,201)
        self.data=response.json()
        self.detail=self.url+self.data["id"]+"/"

    def post(self,url,data):
        return self.client.post(url,json.dumps(data),content_type="application/json")

    def analyze(self,token):
        return self.client.post("/api/v1/analyze/",json.dumps({"message":"Synthetic"}),content_type="application/json",HTTP_AUTHORIZATION="Bearer "+token)

    def test_rotation(self):
        self.assertEqual(self.analyze(self.data["token"]).status_code,200)
        response=self.post(self.detail,{"expires_in_days":30})
        self.assertEqual(response.status_code,200)
        new=response.json()
        self.assertEqual(new["id"],self.data["id"])
        self.assertEqual(new["scope"],"analyze_basic")
        self.assertNotEqual(new["token"],self.data["token"])
        self.assertEqual(self.analyze(self.data["token"]).status_code,401)
        self.assertEqual(self.analyze(new["token"]).status_code,200)
        key=IntegrationKey.objects.get(pk=new["id"])
        self.assertEqual(key.total_requests,2)
        self.assertEqual(key.window_count,2)
        self.assertTrue(AuditEvent.objects.filter(organization=self.org,action="integration.rotate",target=new["id"]).exists())

    def test_invalid(self):
        for data in ({"expires_in_days":0},{"expires_in_days":True},{"scope":"analyze"}):
            self.assertEqual(self.post(self.detail,data).status_code,400)
        self.assertEqual(self.analyze(self.data["token"]).status_code,200)

    def test_revoked(self):
        self.assertEqual(self.client.delete(self.detail).status_code,200)
        self.assertEqual(self.post(self.detail,{}).status_code,409)

    def test_foreign(self):
        other=Organization.objects.create(name="Other")
        Membership.objects.create(organization=other,user=self.user,role="owner")
        url=f"/api/organizations/{other.pk}/credentials/{self.data['id']}/"
        self.assertEqual(self.post(url,{}).status_code,404)

    def test_viewer(self):
        Membership.objects.filter(organization=self.org,user=self.user).update(role="viewer")
        self.assertEqual(self.post(self.detail,{}).status_code,403)

    def test_anonymous(self):
        self.client.logout()
        self.assertEqual(self.post(self.detail,{}).status_code,401)

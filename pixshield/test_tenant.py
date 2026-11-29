from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization, Membership, Investigation
class TenantTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="analyst",password="test-password")
        self.other=get_user_model().objects.create_user(username="other",password="test-password")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(user=self.user,organization=self.org,role="analyst")
        self.url=f"/api/organizations/{self.org.id}/investigations/"
    def test_anonymous(self):
        self.assertEqual(self.client.get(self.url).status_code,401)
    def test_cross_tenant(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code,404)
        self.assertEqual(self.client.post(self.url,{"message":"urgente"},content_type="application/json").status_code,404)
    def test_persist(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(self.url,{"message":"urgente"},content_type="application/json").status_code,201)
        self.assertEqual(Investigation.objects.count(),1)
        self.assertEqual(len(self.client.get(self.url).json()["investigations"]),1)
    def test_viewer(self):
        Membership.objects.filter(user=self.user).update(role="viewer")
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(self.url,{"message":"urgente"},content_type="application/json").status_code,403)
    def test_org_creation(self):
        self.client.force_login(self.user)
        response=self.client.post("/api/organizations/",{"name":"New"},content_type="application/json")
        self.assertEqual(response.status_code,201)
        self.assertTrue(Membership.objects.filter(user=self.user,organization_id=response.json()["id"],role="owner").exists())
    def test_session(self):
        self.assertEqual(self.client.post("/api/session/",{"username":"analyst","password":"test-password"},content_type="application/json").status_code,200)
        self.assertTrue(self.client.get("/api/session/").json()["authenticated"])

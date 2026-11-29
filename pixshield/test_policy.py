from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,Alert,Case,AutomationPolicy
class PolicyTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="policy")
        self.a=Organization.objects.create(name="A")
        self.b=Organization.objects.create(name="B")
        self.m=Membership.objects.create(user=self.u,organization=self.a,role="owner")
        self.client.force_login(self.u)
        self.base=f"/api/organizations/{self.a.pk}/"
    def patch(self,data):
        return self.client.patch(self.base+"policy/",data,content_type="application/json")
    def investigate(self):
        return self.client.post(self.base+"investigations/",{"message":"urgente"},content_type="application/json")
    def test_default_off(self):
        self.investigate()
        self.assertFalse(Alert.objects.exists())
    def test_auto(self):
        self.assertEqual(self.patch({"enabled":True,"threshold":20}).status_code,200)
        self.assertEqual(self.investigate().status_code,201)
        self.assertEqual(Alert.objects.count(),1)
    def test_escalate(self):
        self.patch({"enabled":True,"threshold":20,"escalate":True})
        self.investigate()
        self.assertEqual(Case.objects.count(),1)
        self.assertIsNotNone(Alert.objects.get().case_id)
    def test_preview(self):
        self.investigate()
        r=self.client.post(self.base+"policy/",{"enabled":True,"threshold":20},content_type="application/json")
        self.assertEqual(r.json()["matched"],1)
        self.assertFalse(AutomationPolicy.objects.exists())
        self.assertFalse(Alert.objects.exists())
    def test_invalid(self):
        self.assertEqual(self.patch({"threshold":True}).status_code,400)
    def test_viewer(self):
        self.m.role="viewer";self.m.save()
        self.assertEqual(self.patch({"enabled":True}).status_code,403)
    def test_foreign(self):
        self.assertEqual(self.client.get(f"/api/organizations/{self.b.pk}/policy/").status_code,404)

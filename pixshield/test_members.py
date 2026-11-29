from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization, Membership, AuditEvent
class MemberTests(TestCase):
    def setUp(self):
        self.owner=get_user_model().objects.create_user(username="owner")
        self.other=get_user_model().objects.create_user(username="other")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(organization=self.org,user=self.owner,role="owner")
        self.client.force_login(self.owner)
        self.url=f"/api/organizations/{self.org.pk}/members/"
    def test_add(self):
        self.assertEqual(self.client.post(self.url,{"username":"other","role":"viewer"},content_type="application/json").status_code,200)
        self.assertTrue(Membership.objects.filter(user=self.other,organization=self.org,role="viewer").exists())
        self.assertEqual(AuditEvent.objects.get().action,"member.set")
    def test_self_protection(self):
        self.assertEqual(self.client.delete(self.url,{"username":"owner"},content_type="application/json").status_code,400)
    def test_no_owner_grant(self):
        self.assertEqual(self.client.post(self.url,{"username":"other","role":"owner"},content_type="application/json").status_code,400)
    def test_nonmember(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_viewer(self):
        Membership.objects.create(organization=self.org,user=self.other,role="viewer")
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code,403)
    def test_remove(self):
        Membership.objects.create(organization=self.org,user=self.other,role="analyst")
        self.assertEqual(self.client.delete(self.url,{"username":"other"},content_type="application/json").status_code,200)
        self.assertFalse(Membership.objects.filter(user=self.other,organization=self.org).exists())

from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,VerificationSource,AuditEvent

class SourceRegistryTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="source-owner")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(organization=self.org,user=self.user,role="owner")
        self.client.force_login(self.user)
        self.url=f"/api/organizations/{self.org.pk}/verification-sources/"
    def post(self,**extra):
        return self.client.post(self.url,{"reference":"bank-a","source_type":"bank_record","evidence_kinds":["payment","refund"],**extra},content_type="application/json")
    def test_registration_not_trust(self):
        r=self.post()
        self.assertEqual(r.status_code,201)
        self.assertFalse(r.json()["identity_verified"])
        self.assertFalse(r.json()["eligible_for_attestation"])
        self.assertTrue(AuditEvent.objects.filter(action="source.register").exists())
    def test_retry(self):
        self.post()
        self.assertEqual(self.post(evidence_kinds=["refund","payment"]).status_code,200)
        self.assertEqual(VerificationSource.objects.count(),1)
    def test_conflict(self):
        self.post()
        self.assertEqual(self.post(evidence_kinds=["payment"]).status_code,409)
    def test_invalid_scope(self):
        self.assertEqual(self.post(evidence_kinds=["delivery"]).status_code,400)
    def test_invalid_type(self):
        self.assertEqual(self.post(source_type="arbitrary").status_code,400)
    def test_duplicate_scope(self):
        self.assertEqual(self.post(evidence_kinds=["payment","payment"]).status_code,400)
    def test_revoke(self):
        i=self.post().json()["id"]
        url=self.url+i+"/revoke/"
        self.assertEqual(self.client.post(url).json()["status"],"revoked")
        self.assertEqual(self.client.post(url).status_code,200)
        self.assertEqual(AuditEvent.objects.filter(action="source.revoke").count(),1)
        self.assertEqual(self.post().status_code,409)
    def test_viewer(self):
        Membership.objects.update(role="viewer")
        self.assertEqual(self.post().status_code,403)
        self.assertEqual(self.client.get(self.url).status_code,200)
    def test_analyst(self):
        Membership.objects.update(role="analyst")
        self.assertEqual(self.post().status_code,403)
    def test_isolation(self):
        other=Organization.objects.create(name="B")
        i=self.post().json()["id"]
        Membership.objects.create(organization=other,user=self.user,role="owner")
        url=f"/api/organizations/{other.pk}/verification-sources/"
        self.assertEqual(self.client.get(url).json()["sources"],[])
        self.assertEqual(self.client.post(url+i+"/revoke/").status_code,404)
    def test_anonymous(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code,401)
    def test_cache(self):
        self.assertIn("no-store",self.client.get(self.url)["Cache-Control"])

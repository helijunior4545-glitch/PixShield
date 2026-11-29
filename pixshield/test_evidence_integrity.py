from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization, Membership, CommercialTransaction, TransactionEvidence

class IntegrityTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="integrity")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(user=self.user,organization=self.org,role="analyst")
        self.client.force_login(self.user)
        self.row=CommercialTransaction.objects.create(organization=self.org,reference="one",amount_cents=10000)
        self.base=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.row.pk}/evidence/"
        response=self.client.post(self.base,{"kind":"payment","source_reference":"ref","content_sha256":"a"*64,"occurred_at":"2025-01-01T12:00:00-03:00"},content_type="application/json")
        self.assertEqual(response.status_code,201)
        self.item=TransactionEvidence.objects.get(pk=response.json()["id"])
        self.url=self.base+str(self.item.pk)+"/integrity/"
    def test_match(self):
        self.assertEqual(self.client.get(self.url).json()["integrity"],"match")
    def test_tamper(self):
        TransactionEvidence.objects.filter(pk=self.item.pk).update(kind="delivery")
        self.assertEqual(self.client.get(self.url).json()["integrity"],"mismatch")
    def test_digest_tamper(self):
        TransactionEvidence.objects.filter(pk=self.item.pk).update(content_sha256="b"*64)
        self.assertEqual(self.client.get(self.url).json()["integrity"],"mismatch")
    def test_legacy(self):
        TransactionEvidence.objects.filter(pk=self.item.pk).update(record_sha256="")
        self.assertEqual(self.client.get(self.url).json()["integrity"],"unsealed")
    def test_no_truth_claim(self):
        self.assertEqual(self.client.get(self.url).json()["verification"],"unverified")
    def test_cross_tenant(self):
        Membership.objects.all().delete()
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_no_cache(self):
        self.assertIn("no-store",self.client.get(self.url)["Cache-Control"])

from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence
from .evidence_integrity import record_digest

class VerificationSourceTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="verification-plan")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(organization=self.org,user=self.user,role="viewer")
        self.client.force_login(self.user)
        self.tx=CommercialTransaction.objects.create(organization=self.org,reference="a",amount_cents=10000)
        self.url=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.tx.pk}/verification-plan/"
    def add(self,kind="payment"):
        e=TransactionEvidence.objects.create(commercial_transaction=self.tx,actor=self.user,kind=kind,source_reference="a",content_sha256="a"*64)
        e.record_sha256=record_digest(e)
        e.save(update_fields=["record_sha256"])
        return e
    def test_payment_sources(self):
        self.add()
        p=self.client.get(self.url).json()["plans"][0]
        self.assertIn("bank_record",p["candidate_source_types"])
        self.assertFalse(p["independently_verified"])
        self.assertFalse(p["source_authenticated"])
    def test_hash_not_truth(self):
        self.add()
        p=self.client.get(self.url).json()["plans"][0]
        self.assertEqual(p["integrity"],"match")
        self.assertEqual(p["status"],"awaiting_independent_source")
    def test_tamper(self):
        e=self.add()
        TransactionEvidence.objects.filter(pk=e.pk).update(content_sha256="b"*64)
        self.assertEqual(self.client.get(self.url).json()["plans"][0]["status"],"integrity_conflict")
    def test_unknown_source(self):
        self.add("other")
        self.assertEqual(self.client.get(self.url).json()["plans"][0]["candidate_source_types"],[])
    def test_empty(self):
        self.assertEqual(self.client.get(self.url).json()["conclusion"],"inconclusive")
    def test_isolation(self):
        Membership.objects.all().delete()
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_anonymous(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code,401)
    def test_read_only(self):
        self.assertEqual(self.client.post(self.url,{}).status_code,405)
    def test_cache(self):
        self.assertIn("no-store",self.client.get(self.url)["Cache-Control"])

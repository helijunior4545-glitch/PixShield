from unittest.mock import patch
from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence
from .evidence_integrity import record_digest
from .manipulation_review import manipulation_review

class ManipulationReviewTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="manipulation")
        self.o=Organization.objects.create(name="A")
        self.m=Membership.objects.create(organization=self.o,user=self.u,role="owner")
        self.tx=CommercialTransaction.objects.create(organization=self.o,reference="a",amount_cents=100)
        self.url=f"/api/organizations/{self.o.pk}/commercial-transactions/{self.tx.pk}/manipulation-review/"
        self.client.force_login(self.u)
    def item(self,digest="a"*64,ref="ref",kind="payment",sealed=True):
        i=TransactionEvidence.objects.create(commercial_transaction=self.tx,actor=self.u,kind=kind,source_reference=ref,content_sha256=digest)
        if sealed:
            i.record_sha256=record_digest(i)
            i.save(update_fields=["record_sha256"])
        return i
    def test_clean(self):
        r=manipulation_review([self.item()])
        self.assertFalse(r["review_signals"])
        self.assertFalse(r["original_content_verified"])
        self.assertEqual(r["conclusion"],"inconclusive")
    def test_mismatch(self):
        i=self.item()
        TransactionEvidence.objects.filter(pk=i.pk).update(content_sha256="b"*64)
        r=self.client.get(self.url).json()
        self.assertEqual(r["review_signals"][0]["code"],"record_integrity_mismatch")
    def test_unsealed(self):
        r=manipulation_review([self.item(sealed=False)])
        self.assertFalse(r["review_signals"])
        self.assertEqual(r["verification_gaps"][0]["code"],"missing_record_seal")
    def test_divergence(self):
        a,b=self.item(),self.item("b"*64)
        r=manipulation_review([a,b])
        self.assertEqual(r["review_signals"][0]["evidence_ids"],[str(a.pk),str(b.pk)])
        self.assertEqual(r["review_signals"][0]["classification"],"declared_content_divergence")
    def test_same_digest(self):
        self.assertFalse(manipulation_review([self.item(),self.item()])["review_signals"])
    def test_distinct_kind(self):
        self.assertFalse(manipulation_review([self.item(),self.item("b"*64,kind="delivery")])["review_signals"])
    def test_distinct_reference(self):
        self.assertFalse(manipulation_review([self.item(),self.item("b"*64,ref="other")])["review_signals"])
    def test_invalid_digest(self):
        r=manipulation_review([self.item("z"*64)])
        self.assertEqual(r["review_signals"][0]["code"],"invalid_content_digest_format")
    def test_unsealed_not_compared(self):
        r=manipulation_review([self.item(),self.item("b"*64,sealed=False)])
        self.assertFalse(r["review_signals"])
    def test_truncated(self):
        self.item()
        self.item("b"*64)
        with patch("pixshield.manipulation_review.LIMIT",1):
            self.assertTrue(self.client.get(self.url).json()["truncated"])
    def test_api(self):
        r=self.client.get(self.url)
        self.assertEqual(r.status_code,200)
        self.assertIn("no-store",r["Cache-Control"])
        self.assertEqual(r.json()["funds_action"],"none")
        self.assertEqual(self.client.post(self.url,{}).status_code,405)
    def test_revoked(self):
        self.m.delete()
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_foreign(self):
        o=Organization.objects.create(name="B")
        Membership.objects.create(organization=o,user=self.u,role="viewer")
        self.assertEqual(self.client.get(self.url.replace(str(self.o.pk),str(o.pk))).status_code,404)

from unittest.mock import patch
from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence
from .evidence_integrity import record_digest

class EvidenceReuseTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="reuse")
        self.o=Organization.objects.create(name="A")
        self.m=Membership.objects.create(organization=self.o,user=self.u,role="owner")
        self.tx=CommercialTransaction.objects.create(organization=self.o,reference="a",amount_cents=100)
        self.other=CommercialTransaction.objects.create(organization=self.o,reference="b",amount_cents=100)
        self.url=f"/api/organizations/{self.o.pk}/commercial-transactions/{self.tx.pk}/evidence-reuse/"
        self.client.force_login(self.u)
    def item(self,tx,ref="ref",digest="a",kind="payment",sealed=True):
        i=TransactionEvidence.objects.create(commercial_transaction=tx,actor=self.u,kind=kind,source_reference=ref,content_sha256=digest*64)
        if sealed:
            i.record_sha256=record_digest(i)
            i.save(update_fields=["record_sha256"])
        return i
    def result(self):
        r=self.client.get(self.url)
        self.assertEqual(r.status_code,200)
        return r.json()
    def test_both(self):
        a=self.item(self.tx)
        b=self.item(self.other)
        s=self.result()["review_signals"][0]
        self.assertEqual(s["evidence_id"],str(a.pk))
        self.assertEqual(s["matches"],[{"evidence_id":str(b.pk),"transaction_id":str(self.other.pk),"match_types":["same_content_digest","same_kind_reference"]}])
    def test_digest(self):
        self.item(self.tx)
        self.item(self.other,ref="other")
        self.assertEqual(self.result()["review_signals"][0]["matches"][0]["match_types"],["same_content_digest"])
    def test_reference(self):
        self.item(self.tx)
        self.item(self.other,digest="b")
        self.assertEqual(self.result()["review_signals"][0]["matches"][0]["match_types"],["same_kind_reference"])
    def test_kind(self):
        self.item(self.tx)
        self.item(self.other,digest="b",kind="delivery")
        self.assertFalse(self.result()["review_signals"])
    def test_same_transaction(self):
        self.item(self.tx)
        self.item(self.tx)
        self.assertFalse(self.result()["review_signals"])
    def test_foreign(self):
        self.item(self.tx)
        o=Organization.objects.create(name="B")
        Membership.objects.create(organization=o,user=self.u,role="owner")
        t=CommercialTransaction.objects.create(organization=o,reference="a",amount_cents=100)
        self.item(t)
        self.assertFalse(self.result()["review_signals"])
    def test_unsealed(self):
        self.item(self.tx)
        b=self.item(self.other,sealed=False)
        r=self.result()
        self.assertFalse(r["review_signals"])
        self.assertIn(str(b.pk),r["excluded_ids"])
    def test_tampered(self):
        self.item(self.tx)
        b=self.item(self.other)
        TransactionEvidence.objects.filter(pk=b.pk).update(content_sha256="b"*64)
        self.assertFalse(self.result()["review_signals"])
    def test_local_unsealed(self):
        self.item(self.tx,sealed=False)
        self.item(self.other)
        self.assertFalse(self.result()["review_signals"])
    def test_truncated(self):
        self.item(self.tx)
        self.item(self.other)
        self.item(self.other)
        with patch("pixshield.evidence_reuse.LIMIT",1):
            self.assertTrue(self.result()["truncated"])
    def test_read_only(self):
        r=self.client.get(self.url)
        self.assertIn("no-store",r["Cache-Control"])
        self.assertEqual(r.json()["funds_action"],"none")
        self.assertEqual(self.client.post(self.url,{}).status_code,405)
    def test_revoked(self):
        self.m.delete()
        self.assertEqual(self.client.get(self.url).status_code,404)

    def test_match_response_limit(self):
        self.item(self.tx)
        self.item(self.other)
        self.item(self.other)
        with patch("pixshield.evidence_reuse.MATCH_LIMIT",1):
            r=self.result()
        self.assertTrue(r["truncated"])
        self.assertEqual(sum(len(s["matches"]) for s in r["review_signals"]),1)

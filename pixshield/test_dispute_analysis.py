from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,FinancialDispute,TransactionEvidence,PartyDeclaration,EvidenceAmount
from .evidence_integrity import record_digest

class DisputeAnalysisTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="analysis-owner")
        self.org=Organization.objects.create(name="A")
        self.member=Membership.objects.create(organization=self.org,user=self.user,role="owner")
        self.tx=CommercialTransaction.objects.create(organization=self.org,reference="a",amount_cents=10000)
        self.dispute=FinancialDispute.objects.create(commercial_transaction=self.tx,actor=self.user,reference="d",claimant="buyer",reason="non_delivery",amount_cents=10000)
        self.url=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.tx.pk}/disputes/{self.dispute.pk}/analysis/"
        self.client.force_login(self.user)
    def result(self):
        r=self.client.get(self.url)
        self.assertEqual(r.status_code,200)
        return r.json()
    def evidence(self):
        e=TransactionEvidence.objects.create(commercial_transaction=self.tx,actor=self.user,kind="payment",source_reference="p",content_sha256="a"*64)
        e.record_sha256=record_digest(e)
        e.save(update_fields=["record_sha256"])
        return e
    def test_empty(self):
        r=self.result()
        self.assertEqual(r["conclusion"],"inconclusive")
        self.assertEqual(r["funds_action"],"none")
        self.assertEqual(r["trust"],[])
        self.assertEqual(r["snapshot_consistency"],"not_atomic")
    def test_integrated(self):
        e=self.evidence()
        EvidenceAmount.objects.create(evidence=e,actor=self.user,amount_cents=10000)
        for party,position in [("buyer","deny"),("seller","affirm")]:
            PartyDeclaration.objects.create(commercial_transaction=self.tx,actor=self.user,reference=party,party=party,topic="delivery_received",position=position)
        r=self.result()
        self.assertEqual(r["trust"][0]["integrity"],"match")
        self.assertEqual(r["timeline"]["undated"][0]["id"],str(e.pk))
        self.assertEqual(r["reconciliation"]["declared_net_payment_cents"],10000)
        self.assertTrue(next(x for x in r["declarations"]["topics"] if x["topic"]=="delivery_received")["cross_party_conflict"])
        self.assertFalse(r["corroboration"][0]["independently_verified"])
    def test_tamper(self):
        e=self.evidence()
        TransactionEvidence.objects.filter(pk=e.pk).update(content_sha256="b"*64)
        r=self.result()
        self.assertEqual(r["trust"][0]["integrity"],"mismatch")
        self.assertFalse(r["reconciliation"]["arithmetic_available"])
    def test_foreign(self):
        org=Organization.objects.create(name="B")
        tx=CommercialTransaction.objects.create(organization=org,reference="b",amount_cents=100)
        d=FinancialDispute.objects.create(commercial_transaction=tx,actor=self.user,reference="b",claimant="seller",reason="other",amount_cents=100)
        self.assertEqual(self.client.get(self.url.replace(str(self.dispute.pk),str(d.pk))).status_code,404)
    def test_viewer(self):
        self.member.role="viewer"
        self.member.save()
        self.assertEqual(self.client.get(self.url).status_code,200)
        self.assertEqual(self.client.post(self.url,{}).status_code,405)
    def test_revoked(self):
        self.member.delete()
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_cache(self):
        self.assertIn("no-store",self.client.get(self.url)["Cache-Control"])

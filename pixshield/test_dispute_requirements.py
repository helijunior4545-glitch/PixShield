from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,FinancialDispute,TransactionEvidence
from .financial_disputes import REASONS
from .dispute_requirements import MATRIX,requirements
from .evidence_integrity import record_digest

class DisputeRequirementsTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="requirements-owner")
        self.org=Organization.objects.create(name="A")
        self.member=Membership.objects.create(organization=self.org,user=self.user,role="owner")
        self.tx=CommercialTransaction.objects.create(organization=self.org,reference="a",amount_cents=10000000)
        self.dispute=FinancialDispute.objects.create(commercial_transaction=self.tx,actor=self.user,reference="d",claimant="buyer",reason="non_delivery",amount_cents=10000)
        self.url=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.tx.pk}/disputes/{self.dispute.pk}/requirements/"
        self.client.force_login(self.user)
    def evidence(self,kind="payment",sealed=True):
        e=TransactionEvidence.objects.create(commercial_transaction=self.tx,actor=self.user,kind=kind,source_reference="p",content_sha256="a"*64)
        if sealed:
            e.record_sha256=record_digest(e)
            e.save(update_fields=["record_sha256"])
        return e
    def result(self):
        r=self.client.get(self.url)
        self.assertEqual(r.status_code,200)
        return r.json()
    def test_matrix_coverage(self):
        self.assertEqual(set(MATRIX),set(REASONS))
    def test_missing(self):
        r=self.result()
        self.assertEqual({x["status"] for x in r["requirements"]},{"not_recorded"})
        self.assertEqual(r["conclusion"],"inconclusive")
    def test_sealed(self):
        self.evidence()
        p=next(x for x in self.result()["requirements"] if x["kind"]=="payment")
        self.assertEqual(p["status"],"awaiting_verification")
        self.assertFalse(p["independently_verified"])
    def test_unsealed(self):
        self.evidence(sealed=False)
        self.assertEqual(next(x for x in self.result()["requirements"] if x["kind"]=="payment")["status"],"unsealed_review")
    def test_mismatch_precedence(self):
        e=self.evidence()
        self.evidence()
        TransactionEvidence.objects.filter(pk=e.pk).update(content_sha256="b"*64)
        self.assertEqual(next(x for x in self.result()["requirements"] if x["kind"]=="payment")["status"],"integrity_review")
    def test_truncated(self):
        self.assertEqual({x["status"] for x in requirements("non_delivery",[],True)["requirements"]},{"unknown"})
    def test_other_manual(self):
        self.assertTrue(requirements("other",[])["manual_scope_required"])
    def test_symmetry(self):
        before=self.result()
        self.dispute.claimant="seller"
        self.dispute.amount_cents=10000000
        self.dispute.save()
        self.assertEqual(before,self.result())
    def test_foreign_evidence(self):
        org=Organization.objects.create(name="B")
        tx=CommercialTransaction.objects.create(organization=org,reference="b",amount_cents=100)
        TransactionEvidence.objects.create(commercial_transaction=tx,actor=self.user,kind="payment",source_reference="p",content_sha256="a"*64)
        self.assertEqual({x["status"] for x in self.result()["requirements"]},{"not_recorded"})
    def test_revoked(self):
        self.member.delete()
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_viewer_read_only(self):
        self.member.role="viewer"
        self.member.save()
        self.assertEqual(self.client.get(self.url).status_code,200)
        self.assertEqual(self.client.post(self.url,{}).status_code,405)
    def test_cache(self):
        self.assertIn("no-store",self.client.get(self.url)["Cache-Control"])

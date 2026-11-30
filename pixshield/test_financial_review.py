from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence,EvidenceAmount
from .evidence_integrity import record_digest
from .financial_review import financial_review

class FinancialReviewTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="financial-review")
        self.o=Organization.objects.create(name="A")
        self.m=Membership.objects.create(organization=self.o,user=self.u,role="owner")
        self.tx=CommercialTransaction.objects.create(organization=self.o,reference="a",amount_cents=10000)
        self.url=f"/api/organizations/{self.o.pk}/commercial-transactions/{self.tx.pk}/financial-review/"
        self.client.force_login(self.u)
    def item(self,kind,amount=None,ref=None,sealed=True):
        i=TransactionEvidence.objects.create(commercial_transaction=self.tx,actor=self.u,kind=kind,source_reference=ref or kind,content_sha256="a"*64)
        if sealed:
            i.record_sha256=record_digest(i)
            i.save(update_fields=["record_sha256"])
        if amount is not None:EvidenceAmount.objects.create(evidence=i,amount_cents=amount,actor=self.u)
        return i
    def review(self,*items,**kw):
        return financial_review(self.tx,items,**kw)
    def test_overpayment(self):
        r=self.review(self.item("payment",11000))
        self.assertEqual(r["review_signals"][0]["difference_cents"],1000)
    def test_refund(self):
        r=self.review(self.item("payment",100),self.item("refund",101))
        self.assertEqual(r["review_signals"][0]["code"],"declared_refund_exceeds_payment")
    def test_delivery(self):
        self.assertEqual(self.review(self.item("delivery",10001))["review_signals"][0]["code"],"declared_delivery_exceeds_order")
    def test_dispute(self):
        self.assertEqual(self.review(self.item("payment",100),self.item("dispute",101))["review_signals"][0]["code"],"declared_dispute_exceeds_payment")
    def test_partial(self):
        self.assertFalse(self.review(self.item("payment",50),self.item("refund",50))["review_signals"])
    def test_missing_payment(self):
        r=self.review(self.item("refund",100))
        self.assertIsNone(r["categories"]["payment"]["declared_cents"])
        self.assertFalse(r["review_signals"])
    def test_independent_category(self):
        r=self.review(self.item("payment",11000),self.item("delivery"))
        self.assertEqual(r["review_signals"][0]["code"],"declared_payment_exceeds_order")
    def test_duplicate(self):
        r=self.review(self.item("payment",6000),self.item("payment",6000))
        self.assertIsNone(r["categories"]["payment"]["declared_cents"])
        self.assertEqual(r["review_signals"][0]["code"],"repeated_reference_review")
    def test_distinct_installments(self):
        r=self.review(self.item("payment",5000,"a"),self.item("payment",5000,"b"))
        self.assertEqual(r["categories"]["payment"]["declared_cents"],10000)
        self.assertFalse(r["review_signals"])
    def test_unsealed(self):
        self.assertIsNone(self.review(self.item("payment",11000,sealed=False))["categories"]["payment"]["declared_cents"])
    def test_tampered(self):
        i=self.item("payment",11000)
        i.content_sha256="b"*64
        self.assertIsNone(self.review(i)["categories"]["payment"]["declared_cents"])
    def test_truncated(self):
        self.assertFalse(self.review(self.item("payment",11000),truncated=True)["review_signals"])
    def test_scale(self):
        a=self.review(self.item("payment",11000))["review_signals"][0]["code"]
        self.tx.amount_cents=10000000
        b=self.review(self.item("payment",11000000,"large"))["review_signals"][0]["code"]
        self.assertEqual(a,b)
    def test_api(self):
        r=self.client.get(self.url)
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()["funds_action"],"none")
        self.assertIn("no-store",r["Cache-Control"])
        self.assertEqual(self.client.post(self.url,{}).status_code,405)
    def test_revoked(self):
        self.m.delete()
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_foreign(self):
        o=Organization.objects.create(name="B")
        Membership.objects.create(organization=o,user=self.u,role="viewer")
        self.assertEqual(self.client.get(self.url.replace(str(self.o.pk),str(o.pk))).status_code,404)

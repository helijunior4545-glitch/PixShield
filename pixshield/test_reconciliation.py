from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence,EvidenceAmount

class ReconciliationTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="reconciliation")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(user=self.user,organization=self.org,role="analyst")
        self.client.force_login(self.user)
        self.row=CommercialTransaction.objects.create(organization=self.org,reference="one",amount_cents=10000)
        self.base=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.row.pk}/"
    def add(self,kind,ref="ref"):
        response=self.client.post(self.base+"evidence/",{"kind":kind,"source_reference":ref,"content_sha256":"a"*64},content_type="application/json")
        self.assertEqual(response.status_code,201)
        return response.json()["id"]
    def amount(self,pk,amount):
        return self.client.post(self.base+"reconciliation/",{"evidence_id":pk,"amount_cents":amount},content_type="application/json")
    def read(self):
        return self.client.get(self.base+"reconciliation/").json()
    def test_partial(self):
        for kind,ref,amount in [("payment","p1",6000),("payment","p2",4000),("delivery","d1",3000),("refund","r1",1000),("dispute","c1",2000)]:
            self.assertEqual(self.amount(self.add(kind,ref),amount).status_code,201)
        result=self.read()
        self.assertEqual(result["declared_net_payment_cents"],9000)
        self.assertEqual(result["declared_totals_cents"]["delivery"],3000)
        self.assertEqual(result["conclusion"],"inconclusive")
    def test_retry(self):
        pk=self.add("payment")
        self.assertEqual(self.amount(pk,100).status_code,201)
        self.assertEqual(self.amount(pk,100).status_code,200)
        self.assertEqual(self.amount(pk,200).status_code,409)
        self.assertEqual(EvidenceAmount.objects.count(),1)
    def test_missing(self):
        self.add("payment")
        self.assertFalse(self.read()["arithmetic_available"])
    def test_duplicate(self):
        for _ in range(2):self.amount(self.add("payment"),100)
        self.assertFalse(self.read()["arithmetic_available"])
        self.assertEqual(len(self.read()["duplicate_reference_ids"]),1)
    def test_over_refund(self):
        self.amount(self.add("payment"),100)
        self.amount(self.add("refund"),200)
        self.assertIn("declared_refund_exceeds_payment",self.read()["review_signals"])
    def test_tamper(self):
        pk=self.add("payment")
        self.amount(pk,100)
        TransactionEvidence.objects.filter(pk=pk).update(source_reference="changed")
        self.assertFalse(self.read()["arithmetic_available"])
        self.assertEqual(self.amount(pk,100).status_code,409)
    def test_invalid(self):
        pk=self.add("payment")
        for value in (True,0,-1,1.5):self.assertEqual(self.amount(pk,value).status_code,400)
    def test_viewer(self):
        pk=self.add("payment")
        Membership.objects.update(role="viewer")
        self.assertEqual(self.amount(pk,100).status_code,403)
    def test_cross_tenant(self):
        Membership.objects.all().delete()
        self.assertEqual(self.client.get(self.base+"reconciliation/").status_code,404)
    def test_wrong_kind(self):
        self.assertEqual(self.amount(self.add("order"),100).status_code,404)

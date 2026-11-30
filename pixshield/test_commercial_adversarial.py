from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence

class CommercialAdversarialTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="commercial-adversarial")
        self.org=Organization.objects.create(name="A")
        self.other=Organization.objects.create(name="B")
        Membership.objects.create(user=self.user,organization=self.org,role="analyst")
        self.client.force_login(self.user)
        self.tx=CommercialTransaction.objects.create(organization=self.org,reference="a",amount_cents=10000)
        self.foreign=CommercialTransaction.objects.create(organization=self.other,reference="b",amount_cents=10000)
        self.base=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.tx.pk}/"
    def post(self,path,data):
        return self.client.post(self.base+path+"/",data,content_type="application/json")
    def add(self,kind,ref):
        response=self.post("evidence",{"kind":kind,"source_reference":ref,"content_sha256":"a"*64})
        self.assertEqual(response.status_code,201)
        return response.json()["id"]
    def test_all_panels_isolated(self):
        for panel in ("lifecycle","timeline","trust","relationships","reconciliation","declarations"):
            for org in (self.org,self.other):
                url=f"/api/organizations/{org.pk}/commercial-transactions/{self.foreign.pk}/{panel}/"
                self.assertEqual(self.client.get(url).status_code,404)
    def test_tamper_propagates(self):
        order=self.add("order","o")
        payment=self.add("payment","p")
        self.assertEqual(self.post("relationships",{"source":payment,"target":order,"relation":"payment_for"}).status_code,201)
        self.assertEqual(self.post("reconciliation",{"evidence_id":payment,"amount_cents":10000}).status_code,201)
        TransactionEvidence.objects.filter(pk=payment).update(content_sha256="b"*64)
        self.assertTrue(self.client.get(self.base+"relationships/").json()["relationships"][0]["integrity_conflict"])
        self.assertFalse(self.client.get(self.base+"reconciliation/").json()["arithmetic_available"])
        self.assertEqual(self.client.get(self.base+"trust/").json()["integrity_counts"]["mismatch"],1)
        self.assertEqual(next(s for s in self.client.get(self.base+"lifecycle/").json()["stages"] if s["kind"]=="payment")["status"],"integrity_conflict")
    def test_amount_independent(self):
        for amount in (10000,10000000):
            self.tx.amount_cents=amount
            self.tx.save(update_fields=["amount_cents"])
            for panel in ("lifecycle","timeline","trust","relationships","reconciliation","declarations"):
                self.assertEqual(self.client.get(self.base+panel+"/").json()["conclusion"],"inconclusive")
    def test_foreign_amount(self):
        item=TransactionEvidence.objects.create(commercial_transaction=self.foreign,actor=self.user,kind="payment",source_reference="foreign",content_sha256="a"*64)
        self.assertEqual(self.post("reconciliation",{"evidence_id":str(item.pk),"amount_cents":100}).status_code,404)
    def test_revoked_membership(self):
        Membership.objects.all().delete()
        for panel in ("lifecycle","timeline","trust","relationships","reconciliation","declarations"):
            self.assertEqual(self.client.get(self.base+panel+"/").status_code,404)

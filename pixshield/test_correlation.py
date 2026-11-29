from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence

class CorrelationTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="correlation")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(user=self.user,organization=self.org,role="analyst")
        self.client.force_login(self.user)
        self.row=CommercialTransaction.objects.create(organization=self.org,reference="one",amount_cents=10000)
        self.base=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.row.pk}/"
    def add(self,kind,ref="ref",digest="a",date=None):
        response=self.client.post(self.base+"evidence/",{"kind":kind,"source_reference":ref,"content_sha256":digest*64,"occurred_at":date},content_type="application/json")
        self.assertEqual(response.status_code,201)
        return response.json()["id"]
    def read(self):
        return self.client.get(self.base+"correlation/").json()
    def test_groups(self):
        for kind in ("order","payment","delivery"):
            self.add(kind)
        result=self.read()
        self.assertEqual(len(result["groups"]),3)
        self.assertEqual(result["missing_categories"],[])
        self.assertEqual(result["conclusion"],"inconclusive")
    def test_missing(self):
        self.assertEqual(self.read()["missing_categories"],["order","payment","delivery"])
    def test_reference_conflict(self):
        self.add("payment")
        self.add("payment",digest="b")
        self.assertEqual(self.read()["review_signals"][0]["code"],"reference_multiple_hashes")
    def test_sequence(self):
        self.add("order",date="2025-01-02T00:00:00Z")
        self.add("payment",date="2025-01-01T00:00:00Z")
        self.assertEqual(self.read()["review_signals"][0]["code"],"declared_sequence_review")
    def test_tamper(self):
        item=self.add("payment")
        TransactionEvidence.objects.filter(pk=item).update(kind="delivery")
        result=self.read()
        self.assertEqual(result["review_signals"][0]["code"],"record_integrity_mismatch")
        self.assertEqual(result["groups"],[])
    def test_cross_tenant(self):
        Membership.objects.all().delete()
        self.assertEqual(self.client.get(self.base+"correlation/").status_code,404)
    def test_equal_amount(self):
        self.add("payment")
        before=self.read()
        CommercialTransaction.objects.filter(pk=self.row.pk).update(amount_cents=10000000)
        self.assertEqual(before,self.read())
    def test_no_cache(self):
        self.assertIn("no-store",self.client.get(self.base+"correlation/")["Cache-Control"])

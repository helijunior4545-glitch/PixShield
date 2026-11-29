from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization, Membership, CommercialTransaction, TransactionEvidence

class TrustTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="trust")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(user=self.user,organization=self.org,role="analyst")
        self.client.force_login(self.user)
        self.row=CommercialTransaction.objects.create(organization=self.org,reference="one",amount_cents=10000)
        self.base=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.row.pk}/"
    def add(self):
        response=self.client.post(self.base+"evidence/",{"kind":"payment","source_reference":"bank-ref","content_sha256":"a"*64},content_type="application/json")
        self.assertEqual(response.status_code,201)
        return TransactionEvidence.objects.get(pk=response.json()["id"])
    def read(self):
        return self.client.get(self.base+"trust/").json()
    def test_sealed_is_not_verified(self):
        self.add()
        record=self.read()["records"][0]
        self.assertEqual(record["integrity"],"match")
        self.assertEqual(record["trust"],"declared")
        self.assertEqual(record["source_authentication"],"not_verified")
        self.assertFalse(record["eligible_for_verified_conclusion"])
    def test_conflict(self):
        item=self.add()
        TransactionEvidence.objects.filter(pk=item.pk).update(kind="delivery")
        self.assertEqual(self.read()["records"][0]["trust"],"integrity_conflict")
    def test_legacy(self):
        item=self.add()
        TransactionEvidence.objects.filter(pk=item.pk).update(record_sha256="")
        self.assertEqual(self.read()["records"][0]["origin"],"unconfirmed")
    def test_empty(self):
        self.assertEqual(self.read()["conclusion"],"inconclusive")
    def test_same_criteria(self):
        self.add()
        before=self.read()["records"]
        CommercialTransaction.objects.filter(pk=self.row.pk).update(amount_cents=10000000)
        self.assertEqual(before,self.read()["records"])
    def test_cross_tenant(self):
        Membership.objects.all().delete()
        self.assertEqual(self.client.get(self.base+"trust/").status_code,404)
    def test_viewer(self):
        Membership.objects.update(role="viewer")
        self.assertEqual(self.client.get(self.base+"trust/").status_code,200)
    def test_anonymous(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.base+"trust/").status_code,401)
    def test_no_cache(self):
        self.assertIn("no-store",self.client.get(self.base+"trust/")["Cache-Control"])

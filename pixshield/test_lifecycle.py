from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence
from .lifecycle import reconstruct

class LifecycleTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="lifecycle")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(user=self.user,organization=self.org,role="analyst")
        self.client.force_login(self.user)
        self.row=CommercialTransaction.objects.create(organization=self.org,reference="one",amount_cents=10000)
        self.base=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.row.pk}/"
    def add(self,kind,**extra):
        response=self.client.post(self.base+"evidence/",{"kind":kind,"source_reference":"ref","content_sha256":"a"*64,**extra},content_type="application/json")
        self.assertEqual(response.status_code,201)
        return response.json()["id"]
    def read(self):
        return self.client.get(self.base+"lifecycle/").json()
    def stage(self,kind):
        return next(s for s in self.read()["stages"] if s["kind"]==kind)
    def test_empty(self):
        self.assertEqual(self.stage("payment")["status"],"not_recorded")
    def test_declared(self):
        self.add("payment")
        self.assertEqual(self.stage("payment")["status"],"declared")
        self.assertFalse(self.stage("payment")["independently_verified"])
    def test_dates(self):
        self.add("payment",occurred_at="2025-01-02T12:00:00Z")
        self.add("payment",occurred_at="2025-01-01T12:00:00Z")
        self.add("payment")
        stage=self.stage("payment")
        self.assertTrue(stage["first_declared_at"].startswith("2025-01-01"))
        self.assertEqual(stage["undated_count"],1)
    def test_conflict(self):
        item=self.add("payment")
        TransactionEvidence.objects.filter(pk=item).update(source_reference="changed")
        self.assertEqual(self.stage("payment")["status"],"integrity_conflict")
    def test_mixed(self):
        item=self.add("payment")
        self.add("payment")
        TransactionEvidence.objects.filter(pk=item).update(source_reference="changed")
        self.assertEqual(self.stage("payment")["status"],"declared_with_conflict")
    def test_truncated(self):
        self.assertEqual(reconstruct([],True)["stages"][0]["status"],"unknown")
    def test_no_verdict(self):
        for kind in ("order","payment","delivery"):
            self.add(kind)
        self.assertEqual(self.read()["conclusion"],"inconclusive")
    def test_cross_tenant(self):
        Membership.objects.all().delete()
        self.assertEqual(self.client.get(self.base+"lifecycle/").status_code,404)
    def test_viewer(self):
        Membership.objects.update(role="viewer")
        self.assertEqual(self.client.get(self.base+"lifecycle/").status_code,200)
    def test_no_cache(self):
        self.assertIn("no-store",self.client.get(self.base+"lifecycle/")["Cache-Control"])

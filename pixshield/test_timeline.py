from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization, Membership, CommercialTransaction, TransactionEvidence

class TimelineTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="timeline")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(user=self.user,organization=self.org,role="analyst")
        self.client.force_login(self.user)
        self.row=CommercialTransaction.objects.create(organization=self.org,reference="one",amount_cents=10000)
        self.base=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.row.pk}/"
    def add(self,kind="order",**extra):
        return self.client.post(self.base+"evidence/",{"kind":kind,"source_reference":"ref","content_sha256":"a"*64,**extra},content_type="application/json")
    def read(self):
        return self.client.get(self.base+"timeline/").json()
    def test_chronology(self):
        self.assertEqual(self.add("payment",occurred_at="2025-01-02T12:00:00Z").status_code,201)
        self.assertEqual(self.add("order",occurred_at="2025-01-01T12:00:00-03:00").status_code,201)
        self.assertEqual([i["kind"] for i in self.read()["dated"]],["order","payment"])
    def test_undated(self):
        self.add()
        self.assertIsNone(self.read()["undated"][0]["occurred_at"])
    def test_invalid_dates(self):
        for value in ("2025-01-01T12:00:00","bad","9999-01-01T12:00:00Z",True):
            self.assertEqual(self.add(occurred_at=value).status_code,400)
    def test_missing(self):
        self.add()
        self.assertEqual(self.read()["missing_categories"],["payment","delivery"])
    def test_no_verdict(self):
        for kind in ("order","payment","delivery"):
            self.add(kind)
        self.assertEqual(self.read()["conclusion"],"inconclusive")
    def test_cross_tenant(self):
        Membership.objects.all().delete()
        self.assertEqual(self.client.get(self.base+"timeline/").status_code,404)
    def test_viewer(self):
        Membership.objects.update(role="viewer")
        self.assertEqual(self.client.get(self.base+"timeline/").status_code,200)
        self.assertEqual(self.add().status_code,403)
    def test_no_cache(self):
        self.assertIn("no-store",self.client.get(self.base+"timeline/")["Cache-Control"])

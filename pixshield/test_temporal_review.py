from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence
from .evidence_integrity import record_digest
from .temporal_review import temporal_review

class TemporalReviewTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="temporal")
        self.o=Organization.objects.create(name="A")
        self.m=Membership.objects.create(organization=self.o,user=self.u,role="owner")
        self.tx=CommercialTransaction.objects.create(organization=self.o,reference="a",amount_cents=100)
        self.now=timezone.now()-timedelta(days=2)
        self.url=f"/api/organizations/{self.o.pk}/commercial-transactions/{self.tx.pk}/temporal-review/"
        self.client.force_login(self.u)
    def item(self,kind,hour=None,sealed=True):
        i=TransactionEvidence.objects.create(commercial_transaction=self.tx,actor=self.u,kind=kind,source_reference=kind,content_sha256="a"*64,occurred_at=self.now+timedelta(hours=hour) if hour is not None else None)
        if sealed:
            i.record_sha256=record_digest(i)
            i.save(update_fields=["record_sha256"])
        return i
    def test_reversed(self):
        a,b=self.item("payment",2),self.item("refund",1)
        r=temporal_review([a,b])
        self.assertEqual(r["review_signals"][0]["evidence_ids"],[str(a.pk),str(b.pk)])
        self.assertEqual(r["conclusion"],"inconclusive")
    def test_normal(self):
        self.assertFalse(temporal_review([self.item("payment",1),self.item("refund",2)])["review_signals"])
    def test_equal(self):
        self.assertFalse(temporal_review([self.item("payment",1),self.item("refund",1)])["review_signals"])
    def test_delivery_before_payment(self):
        self.assertFalse(temporal_review([self.item("payment",2),self.item("delivery",1)])["review_signals"])
    def test_ambiguous(self):
        r=temporal_review([self.item("payment",2),self.item("payment",3),self.item("refund",1)])
        self.assertFalse(r["review_signals"])
        self.assertIn("ambiguous",[c["status"] for c in r["comparisons"]])
    def test_truncated(self):
        self.assertFalse(temporal_review([self.item("payment",2),self.item("refund",1)],True)["review_signals"])
    def test_unsealed(self):
        r=temporal_review([self.item("payment",2,False),self.item("refund",1)])
        self.assertFalse(r["review_signals"])
        self.assertEqual(r["excluded"][0]["reason"],"unsealed")
    def test_tampered(self):
        i=self.item("payment",2)
        i.content_sha256="b"*64
        self.assertEqual(temporal_review([i])["excluded"][0]["reason"],"mismatch")
    def test_undated(self):
        i=self.item("payment")
        self.assertEqual(temporal_review([i])["undated_ids"],[str(i.pk)])
    def test_after_recording(self):
        i=self.item("payment",72)
        self.assertEqual(temporal_review([i])["review_signals"][0]["code"],"declared_event_after_recording")
    def test_api(self):
        r=self.client.get(self.url)
        self.assertEqual(r.status_code,200)
        self.assertIn("no-store",r["Cache-Control"])
        self.assertEqual(r.json()["funds_action"],"none")
        self.assertEqual(self.client.post(self.url,{}).status_code,405)
    def test_revoked(self):
        self.m.delete()
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_foreign(self):
        other=Organization.objects.create(name="B")
        Membership.objects.create(organization=other,user=self.u,role="viewer")
        self.assertEqual(self.client.get(self.url.replace(str(self.o.pk),str(other.pk))).status_code,404)

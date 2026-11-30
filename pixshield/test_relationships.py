from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence,EvidenceRelationship,AuditEvent

class RelationshipTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="relationships")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(user=self.user,organization=self.org,role="analyst")
        self.client.force_login(self.user)
        self.row=CommercialTransaction.objects.create(organization=self.org,reference="one",amount_cents=10000)
        self.base=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.row.pk}/"
        self.order=self.add("order")
        self.payment=self.add("payment")
    def add(self,kind):
        response=self.client.post(self.base+"evidence/",{"kind":kind,"source_reference":"ref","content_sha256":"a"*64},content_type="application/json")
        self.assertEqual(response.status_code,201)
        return response.json()["id"]
    def post(self,**extra):
        return self.client.post(self.base+"relationships/",{"source":self.payment,"target":self.order,"relation":"payment_for",**extra},content_type="application/json")
    def test_create(self):
        self.assertEqual(self.post().status_code,201)
        self.assertTrue(AuditEvent.objects.filter(action="evidence.relationship").exists())
        self.assertEqual(self.client.get(self.base+"relationships/").json()["relationships"][0]["verification"],"unverified")
    def test_retry(self):
        self.post()
        self.assertEqual(self.post().status_code,200)
        self.assertEqual(EvidenceRelationship.objects.count(),1)
    def test_multiple_payments(self):
        self.post()
        self.assertEqual(self.post(source=self.add("payment")).status_code,201)
        self.assertEqual(EvidenceRelationship.objects.count(),2)
    def test_wrong_kind(self):
        self.assertEqual(self.post(relation="refund_for").status_code,400)
    def test_self(self):
        self.assertEqual(self.post(target=self.payment).status_code,400)
    def test_other_transaction(self):
        other=CommercialTransaction.objects.create(organization=self.org,reference="two",amount_cents=100)
        item=TransactionEvidence.objects.create(commercial_transaction=other,actor=self.user,kind="order",source_reference="ref",content_sha256="a"*64)
        self.assertEqual(self.post(target=str(item.pk)).status_code,404)
    def test_tampered(self):
        TransactionEvidence.objects.filter(pk=self.payment).update(source_reference="changed")
        self.assertEqual(self.post().status_code,409)
    def test_later_tamper(self):
        self.post()
        TransactionEvidence.objects.filter(pk=self.payment).update(source_reference="changed")
        self.assertTrue(self.client.get(self.base+"relationships/").json()["relationships"][0]["integrity_conflict"])
    def test_viewer(self):
        Membership.objects.update(role="viewer")
        self.assertEqual(self.post().status_code,403)
        self.assertEqual(self.client.get(self.base+"relationships/").status_code,200)
    def test_cross_tenant(self):
        Membership.objects.all().delete()
        self.assertEqual(self.post().status_code,404)

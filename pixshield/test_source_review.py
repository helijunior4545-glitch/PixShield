from types import SimpleNamespace
from unittest.mock import patch
from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,PartyDeclaration
from .source_review import source_review

class SourceReviewTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="source-review")
        self.o=Organization.objects.create(name="A")
        self.m=Membership.objects.create(organization=self.o,user=self.u,role="owner")
        self.tx=CommercialTransaction.objects.create(organization=self.o,reference="a",amount_cents=100)
        self.url=f"/api/organizations/{self.o.pk}/commercial-transactions/{self.tx.pk}/source-review/"
        self.client.force_login(self.u)
    def declaration(self,party,position,ref):
        return PartyDeclaration.objects.create(commercial_transaction=self.tx,actor=self.u,reference=ref,party=party,topic="payment_made",position=position)
    def test_cross_party(self):
        a=self.declaration("buyer","affirm","a")
        b=self.declaration("seller","deny","b")
        s=self.client.get(self.url).json()["review_signals"][0]
        self.assertEqual(s["code"],"cross_party_declaration_conflict")
        self.assertEqual(set(s["declaration_ids"]),{str(a.pk),str(b.pk)})
    def test_internal(self):
        self.declaration("buyer","affirm","a")
        self.declaration("buyer","deny","b")
        self.assertEqual(self.client.get(self.url).json()["review_signals"][0]["code"],"internal_party_declaration_conflict")
    def test_unknown(self):
        self.declaration("buyer","unknown","a")
        self.declaration("seller","deny","b")
        self.assertFalse(self.client.get(self.url).json()["review_signals"])
    def test_signed_signals(self):
        item=SimpleNamespace(pk="a")
        row=SimpleNamespace(evidence_id="a")
        result={"observed_conflict":True,"conflicting_key_groups":1,"shared_key_groups":1,"excluded":{"invalid_signature":1}}
        with patch("pixshield.source_review.corroborate",return_value=result) as c:
            r=source_review([item],[row],[],True)
            c.assert_called_once_with(item,[row],True)
        self.assertEqual({s["code"] for s in r["review_signals"]},{"signed_position_conflict","same_key_position_conflict","shared_key_review","excluded_attestation_review"})
        self.assertTrue(r["truncated"])
        self.assertFalse(r["independence_verified"])
    def test_aligned_no_verdict(self):
        item=SimpleNamespace(pk="a")
        row=SimpleNamespace(evidence_id="a")
        with patch("pixshield.source_review.corroborate",return_value={"observed_conflict":False,"conflicting_key_groups":0,"shared_key_groups":0,"excluded":{}}):
            r=source_review([item],[row],[])
        self.assertFalse(r["review_signals"])
        self.assertEqual(r["conclusion"],"inconclusive")
    def test_foreign(self):
        o=Organization.objects.create(name="B")
        Membership.objects.create(organization=o,user=self.u,role="viewer")
        self.assertEqual(self.client.get(self.url.replace(str(self.o.pk),str(o.pk))).status_code,404)
    def test_revoked(self):
        self.m.delete()
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_read_only(self):
        r=self.client.get(self.url)
        self.assertEqual(r.status_code,200)
        self.assertIn("no-store",r["Cache-Control"])
        self.assertEqual(r.json()["funds_action"],"none")
        self.assertEqual(self.client.post(self.url,{}).status_code,405)
    def test_truncated(self):
        self.declaration("buyer","affirm","a")
        self.declaration("seller","deny","b")
        with patch("pixshield.source_review.LIMIT",1):
            r=self.client.get(self.url).json()
        self.assertTrue(r["truncated"])
        self.assertFalse(r["review_signals"])

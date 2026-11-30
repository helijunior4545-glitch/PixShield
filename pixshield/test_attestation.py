from django.test import TestCase
from django.contrib.auth import get_user_model
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence,VerificationSource
from .evidence_integrity import record_digest
from .attestation import canonical_payload

class AttestationTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="attestation")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(organization=self.org,user=self.user,role="owner")
        self.client.force_login(self.user)
        self.tx=CommercialTransaction.objects.create(organization=self.org,reference="a",amount_cents=100)
        self.item=TransactionEvidence.objects.create(commercial_transaction=self.tx,actor=self.user,kind="payment",source_reference="p",content_sha256="a"*64)
        self.item.record_sha256=record_digest(self.item)
        self.item.save(update_fields=["record_sha256"])
        self.source=VerificationSource.objects.create(organization=self.org,actor=self.user,reference="bank",source_type="bank_record",evidence_kinds=["payment"])
        self.key=Ed25519PrivateKey.generate()
        self.data={"source_id":str(self.source.pk),"position":"confirm","public_key":self.key.public_key().public_bytes_raw().hex(),"signature":self.key.sign(canonical_payload(self.source,self.item,"confirm")).hex()}
        self.url=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.tx.pk}/evidence/{self.item.pk}/attestation-preview/"
    def post(self,**extra):
        return self.client.post(self.url,{**self.data,**extra},content_type="application/json")
    def test_valid_not_trusted(self):
        r=self.post()
        self.assertEqual(r.status_code,200)
        self.assertTrue(r.json()["signature_matches"])
        self.assertFalse(r.json()["source_authenticated"])
        self.assertFalse(r.json()["independently_verified"])
    def test_changed_position(self):
        self.assertFalse(self.post(position="contradict").json()["signature_matches"])
    def test_wrong_key(self):
        self.assertFalse(self.post(public_key=Ed25519PrivateKey.generate().public_key().public_bytes_raw().hex()).json()["signature_matches"])
    def test_invalid_signature(self):
        self.assertFalse(self.post(signature="00"*64).json()["signature_matches"])
    def test_bad_encoding(self):
        self.assertEqual(self.post(signature="bad").status_code,400)
    def test_tamper(self):
        TransactionEvidence.objects.filter(pk=self.item.pk).update(content_sha256="b"*64)
        self.assertEqual(self.post().status_code,409)
    def test_scope(self):
        VerificationSource.objects.filter(pk=self.source.pk).update(evidence_kinds=["refund"])
        self.assertEqual(self.post().status_code,409)
    def test_revoked(self):
        from django.utils import timezone
        VerificationSource.objects.filter(pk=self.source.pk).update(revoked_at=timezone.now())
        self.assertEqual(self.post().status_code,409)
    def test_isolation(self):
        Membership.objects.all().delete()
        self.assertEqual(self.post().status_code,404)
    def test_viewer(self):
        Membership.objects.update(role="viewer")
        self.assertEqual(self.post().status_code,403)
    def test_no_persistence(self):
        self.assertFalse(self.post().json()["persisted"])
    def test_cache(self):
        self.assertIn("no-store",self.post()["Cache-Control"])

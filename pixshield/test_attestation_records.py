import uuid
from datetime import timedelta
from django.utils import timezone
from django.test import TestCase
from django.contrib.auth import get_user_model
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence,VerificationSource,EvidenceAttestation
from .evidence_integrity import record_digest
from .attestation_records import signed_payload

class AttestationRecordTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="attestation-record")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(organization=self.org,user=self.user,role="owner")
        self.client.force_login(self.user)
        self.tx=CommercialTransaction.objects.create(organization=self.org,reference="a",amount_cents=100)
        self.item=TransactionEvidence.objects.create(commercial_transaction=self.tx,actor=self.user,kind="payment",source_reference="p",content_sha256="a"*64)
        self.item.record_sha256=record_digest(self.item)
        self.item.save(update_fields=["record_sha256"])
        self.source=VerificationSource.objects.create(organization=self.org,actor=self.user,reference="bank",source_type="bank_record",evidence_kinds=["payment"])
        self.key=Ed25519PrivateKey.generate()
        self.enroll=f"/api/organizations/{self.org.pk}/verification-sources/{self.source.pk}/key/"
        self.url=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.tx.pk}/evidence/{self.item.pk}/attestations/"
        self.public=self.key.public_key().public_bytes_raw().hex()
        self.assertEqual(self.post(self.enroll,{"public_key":self.public}).status_code,201)
    def post(self,url,data):
        return self.client.post(url,data,content_type="application/json")
    def payload(self,issued=None,nonce=None):
        issued=issued or timezone.now()
        nonce=nonce or uuid.uuid4()
        return {"source_id":str(self.source.pk),"position":"confirm","nonce":str(nonce),"issued_at":issued.isoformat(),"signature":self.key.sign(signed_payload(self.source,self.item,"confirm",nonce,issued)).hex()}
    def test_persist(self):
        r=self.post(self.url,self.payload())
        self.assertEqual(r.status_code,201)
        self.assertFalse(r.json()["independently_verified"])
        self.assertEqual(EvidenceAttestation.objects.count(),1)
    def test_replay(self):
        data=self.payload()
        self.assertEqual(self.post(self.url,data).status_code,201)
        self.assertEqual(self.post(self.url,data).status_code,409)
        self.assertEqual(EvidenceAttestation.objects.count(),1)
    def test_expired(self):
        self.assertEqual(self.post(self.url,self.payload(timezone.now()-timedelta(minutes=6))).status_code,409)
    def test_future(self):
        self.assertEqual(self.post(self.url,self.payload(timezone.now()+timedelta(minutes=1))).status_code,409)
    def test_nonce_tamper(self):
        data=self.payload()
        data["nonce"]=str(uuid.uuid4())
        self.assertEqual(self.post(self.url,data).status_code,400)
    def test_key_replacement(self):
        self.assertEqual(self.post(self.enroll,{"public_key":Ed25519PrivateKey.generate().public_key().public_bytes_raw().hex()}).status_code,409)
    def test_key_retry(self):
        self.assertEqual(self.post(self.enroll,{"public_key":self.public}).status_code,200)
    def test_revoked(self):
        self.source.revoked_at=timezone.now()
        self.source.save(update_fields=["revoked_at"])
        self.assertEqual(self.post(self.url,self.payload()).status_code,409)
    def test_viewer(self):
        Membership.objects.update(role="viewer")
        self.assertEqual(self.post(self.url,self.payload()).status_code,403)
    def test_isolation(self):
        Membership.objects.all().delete()
        self.assertEqual(self.post(self.url,self.payload()).status_code,404)
    def test_tamper(self):
        TransactionEvidence.objects.filter(pk=self.item.pk).update(content_sha256="b"*64)
        self.assertEqual(self.post(self.url,self.payload()).status_code,409)

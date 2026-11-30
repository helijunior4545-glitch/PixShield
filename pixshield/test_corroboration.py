import uuid
from django.utils import timezone
from django.test import TestCase
from django.contrib.auth import get_user_model
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence,VerificationSource,AttestationKey,EvidenceAttestation
from .evidence_integrity import record_digest
from .attestation_records import signed_payload
from .corroboration import corroborate

class CorroborationTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="corroboration")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(organization=self.org,user=self.user,role="owner")
        self.client.force_login(self.user)
        self.tx=CommercialTransaction.objects.create(organization=self.org,reference="a",amount_cents=100)
        self.item=TransactionEvidence.objects.create(commercial_transaction=self.tx,actor=self.user,kind="payment",source_reference="p",content_sha256="a"*64)
        self.item.record_sha256=record_digest(self.item)
        self.item.save(update_fields=["record_sha256"])
        self.url=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.tx.pk}/evidence/{self.item.pk}/corroboration/"
    def add(self,position="confirm",private=None,key=None):
        private=private or Ed25519PrivateKey.generate()
        if key is None:
            source=VerificationSource.objects.create(organization=self.org,actor=self.user,reference=str(uuid.uuid4()),source_type="bank_record",evidence_kinds=["payment"])
            key=AttestationKey.objects.create(source=source,public_key=private.public_key().public_bytes_raw().hex())
        nonce=uuid.uuid4()
        issued=timezone.now()
        row=EvidenceAttestation.objects.create(key=key,evidence=self.item,nonce=nonce,issued_at=issued,position=position,signature=private.sign(signed_payload(key.source,self.item,position,nonce,issued)).hex(),record_sha256=self.item.record_sha256)
        return row,private
    def result(self):
        return self.client.get(self.url).json()
    def test_empty(self):
        self.assertEqual(self.result()["pattern"],"insufficient")
    def test_aligned_not_independent(self):
        self.add();self.add()
        r=self.result()
        self.assertEqual(r["pattern"],"aligned_confirmations")
        self.assertFalse(r["independently_verified"])
        self.assertEqual(r["conclusion"],"inconclusive")
    def test_conflict(self):
        self.add();self.add("contradict")
        self.assertTrue(self.result()["observed_conflict"])
    def test_shared_key(self):
        _,private=self.add()
        self.add(private=private)
        r=self.result()
        self.assertEqual(r["valid_key_groups"],1)
        self.assertEqual(r["shared_key_groups"],1)
    def test_repeat_source(self):
        row,private=self.add()
        self.add(private=private,key=row.key)
        self.assertEqual(self.result()["positions"]["confirm"],1)
    def test_internal_conflict(self):
        row,private=self.add()
        self.add("contradict",private,row.key)
        self.assertEqual(self.result()["conflicting_key_groups"],1)
    def test_revoked(self):
        row,_=self.add()
        VerificationSource.objects.filter(pk=row.key.source_id).update(revoked_at=timezone.now())
        self.assertEqual(self.result()["excluded"]["revoked_source"],1)
    def test_signature_tamper(self):
        row,_=self.add()
        EvidenceAttestation.objects.filter(pk=row.pk).update(signature="00"*64)
        self.assertEqual(self.result()["excluded"]["invalid_signature"],1)
    def test_evidence_tamper(self):
        self.add()
        TransactionEvidence.objects.filter(pk=self.item.pk).update(content_sha256="b"*64)
        self.assertEqual(self.result()["excluded"]["integrity_conflict"],1)
    def test_truncated(self):
        a,_=self.add();b,_=self.add()
        self.assertEqual(corroborate(self.item,[a,b],True)["pattern"],"incomplete")
    def test_isolation(self):
        Membership.objects.all().delete()
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_cache(self):
        self.assertIn("no-store",self.client.get(self.url)["Cache-Control"])

    def test_source_review_real_signatures(self):
        row,private=self.add()
        self.add(private=private)
        self.add("contradict",private,row.key)
        url=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.tx.pk}/source-review/"
        r=self.client.get(url)
        self.assertEqual(r.status_code,200)
        self.assertEqual({s["code"] for s in r.json()["review_signals"]},{"signed_position_conflict","same_key_position_conflict","shared_key_review"})
        self.assertFalse(r.json()["independence_verified"])
    def test_source_review_invalid_signature(self):
        row,_=self.add()
        EvidenceAttestation.objects.filter(pk=row.pk).update(signature="00"*64)
        url=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.tx.pk}/source-review/"
        r=self.client.get(url).json()
        self.assertEqual(r["review_signals"][0]["code"],"excluded_attestation_review")
        self.assertEqual(r["attestation_summaries"][0]["valid_key_groups"],0)

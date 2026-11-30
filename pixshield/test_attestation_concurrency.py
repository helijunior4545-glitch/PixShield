import uuid
from datetime import timedelta
from django.utils import timezone
from django.test import TestCase
from django.contrib.auth import get_user_model
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from .models import Organization,Membership,CommercialTransaction,TransactionEvidence,VerificationSource,EvidenceAttestation
from .evidence_integrity import record_digest
from .attestation_records import signed_payload

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless
from django.db import connection, close_old_connections, connections
from django.test import TransactionTestCase, Client

@skipUnless(connection.vendor=="postgresql","Requires PostgreSQL row locks")
class AttestationConcurrencyTests(TransactionTestCase):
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
    def test_parallel_replay(self):
        data=self.payload()
        barrier=Barrier(8)
        def submit(_):
            close_old_connections()
            try:
                client=Client()
                client.force_login(get_user_model().objects.get(pk=self.user.pk))
                barrier.wait(timeout=30)
                return client.post(self.url,data,content_type="application/json").status_code
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=8) as pool:
            codes=list(pool.map(submit,range(8)))
        self.assertEqual(sorted(codes),[201]+[409]*7)
        self.assertEqual(EvidenceAttestation.objects.count(),1)

    def test_parallel_distinct_nonces(self):
        payloads=[self.payload() for _ in range(4)]
        barrier=Barrier(4)
        def submit(data):
            close_old_connections()
            try:
                client=Client()
                client.force_login(get_user_model().objects.get(pk=self.user.pk))
                barrier.wait(timeout=30)
                return client.post(self.url,data,content_type="application/json").status_code
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=4) as pool:
            codes=list(pool.map(submit,payloads))
        self.assertEqual(codes,[201]*4)
        self.assertEqual(EvidenceAttestation.objects.count(),4)

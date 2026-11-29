from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest import skipUnless
from django.db import connection,close_old_connections,connections
from django.test import Client,TransactionTestCase
from django.utils import timezone
from .models import Organization,IntegrationKey,TransactionEvidence,CommercialTransaction
from .integration import digest
from .evidence_integrity import integrity_status
from .evidence_trust import classify

class AdversarialEvidenceTests(TransactionTestCase):
    def setUp(self):
        self.org=Organization.objects.create(name="A")
        self.token="ps_"+"a"*43
        self.key=IntegrationKey.objects.create(organization=self.org,label="ERP",digest=digest(self.token),scope="evidence_ingest",expires_at=timezone.now()+timedelta(days=1))
        self.data={"transaction_reference":"order-1","amount_cents":10000,"ingestion_id":"event-1","kind":"payment","source_reference":"ref","content_sha256":"a"*64}
    def post(self,extra=None,token=None):
        return Client().post("/api/v1/evidence/",{**self.data,**(extra or {})},content_type="application/json",HTTP_AUTHORIZATION="Bearer "+(token or self.token))
    def test_machine_attribution(self):
        self.assertEqual(self.post().status_code,201)
        item=TransactionEvidence.objects.get()
        self.assertEqual(classify(item)["origin"],"recorded_credential")
        self.assertFalse(classify(item)["eligible_for_verified_conclusion"])
    def test_timestamp_retry(self):
        self.assertEqual(self.post({"occurred_at":"2025-01-01T12:00:00Z"}).status_code,201)
        self.assertEqual(self.post({"occurred_at":"2025-01-01T09:00:00-03:00"}).status_code,200)
        self.assertEqual(self.post({"occurred_at":"2025-01-02T12:00:00Z"}).status_code,409)
    def test_invalid_timestamp(self):
        for value in ("2025-01-01T12:00:00","9999-01-01T12:00:00Z",True):
            self.assertEqual(self.post({"occurred_at":value}).status_code,400)
        self.assertFalse(CommercialTransaction.objects.exists())
    def test_tampered_retry(self):
        self.post()
        TransactionEvidence.objects.update(source_reference="changed")
        self.assertEqual(self.post().status_code,409)
    def test_cross_credential_collision(self):
        self.post()
        token="ps_"+"b"*43
        IntegrationKey.objects.create(organization=self.org,label="Other",digest=digest(token),scope="evidence_ingest",expires_at=timezone.now()+timedelta(days=1))
        self.assertEqual(self.post(token=token).status_code,409)
    def test_forged_tenant(self):
        self.assertEqual(self.post({"organization_id":str(self.org.pk)}).status_code,400)
    @skipUnless(connection.vendor=="postgresql","PostgreSQL locking required")
    def test_parallel_retry(self):
        def worker(_):
            close_old_connections()
            try:
                return self.post().status_code
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(worker,range(8)))
        self.assertEqual(sorted(results),[200]*7+[201])
        self.assertEqual(TransactionEvidence.objects.count(),1)
        self.assertEqual(integrity_status(TransactionEvidence.objects.get()),"match")

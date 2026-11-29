from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from .models import Organization,IntegrationKey,TransactionEvidence,CommercialTransaction
from .integration import digest
from .evidence_integrity import integrity_status

class IngestionTests(TestCase):
    def setUp(self):
        self.org=Organization.objects.create(name="A")
        self.token="ps_"+"a"*43
        self.key=IntegrationKey.objects.create(organization=self.org,label="ERP",digest=digest(self.token),scope="evidence_ingest",expires_at=timezone.now()+timedelta(days=1))
        self.data={"transaction_reference":"order-1","amount_cents":10000,"ingestion_id":"event-1","kind":"payment","source_reference":"ref","content_sha256":"a"*64}
    def post(self,data=None,url="/api/v1/evidence/"):
        return self.client.post(url,self.data if data is None else data,content_type="application/json",HTTP_AUTHORIZATION="Bearer "+self.token)
    def test_ingest(self):
        self.assertEqual(self.post().status_code,201)
        item=TransactionEvidence.objects.get()
        self.assertEqual(item.credential_id,self.key.pk)
        self.assertIsNone(item.actor_id)
        self.assertEqual(integrity_status(item),"match")
    def test_retry(self):
        self.post()
        self.assertEqual(self.post().status_code,200)
        self.assertEqual(TransactionEvidence.objects.count(),1)
    def test_conflict(self):
        self.post()
        self.assertEqual(self.post({**self.data,"content_sha256":"b"*64}).status_code,409)
        self.assertEqual(self.post({**self.data,"amount_cents":2}).status_code,409)
    def test_scope(self):
        self.assertEqual(self.post({},url="/api/v1/analyze/").status_code,403)
        IntegrationKey.objects.update(scope="analyze")
        self.assertEqual(self.post().status_code,403)
    def test_expired(self):
        IntegrationKey.objects.update(expires_at=timezone.now())
        self.assertEqual(self.post().status_code,401)
    def test_revoked(self):
        IntegrationKey.objects.update(active=False)
        self.assertEqual(self.post().status_code,401)
    def test_quota(self):
        IntegrationKey.objects.update(window_start=timezone.now(),window_count=60)
        self.assertEqual(self.post().status_code,429)
    def test_tenant(self):
        other=Organization.objects.create(name="B")
        CommercialTransaction.objects.create(organization=other,reference="order-1",amount_cents=2)
        self.assertEqual(self.post().status_code,201)
        self.assertEqual(TransactionEvidence.objects.get().commercial_transaction.organization_id,self.org.pk)
    def test_invalid(self):
        self.assertEqual(self.post({**self.data,"amount_cents":True}).status_code,400)
        self.assertEqual(CommercialTransaction.objects.count(),0)

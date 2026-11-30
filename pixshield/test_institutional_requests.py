from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,InstitutionalIntegration,CommercialTransaction,FinancialDispute,TransactionEvidence,InstitutionalVerificationRequest,InstitutionalReceipt

class InstitutionalRequestTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="request")
        self.o=Organization.objects.create(name="A")
        self.m=Membership.objects.create(organization=self.o,user=self.u,role="owner")
        self.i=InstitutionalIntegration.objects.create(organization=self.o,actor=self.u,reference="bank",institution_type="bank",scopes=["payment"])
        self.tx=CommercialTransaction.objects.create(organization=self.o,reference="tx",amount_cents=100)
        self.d=FinancialDispute.objects.create(commercial_transaction=self.tx,actor=self.u,reference="claim",claimant="buyer",reason="non_delivery",amount_cents=100)
        self.e=TransactionEvidence.objects.create(commercial_transaction=self.tx,actor=self.u,kind="payment",source_reference="receipt",content_sha256="a"*64)
        self.client.force_login(self.u)
        self.url=f"/api/organizations/{self.o.pk}/institutional-integrations/{self.i.pk}/verification-requests/"
    def post(self):
        return self.client.post(self.url,{"dispute_id":str(self.d.pk),"evidence_id":str(self.e.pk)},content_type="application/json")
    def test_draft(self):
        r=self.post()
        self.assertEqual(r.status_code,201)
        self.assertFalse(r.json()["dispatched"])
        self.assertFalse(r.json()["independently_verified"])
        self.assertEqual(self.post().status_code,200)
        self.assertEqual(InstitutionalVerificationRequest.objects.count(),1)
    def test_scope(self):
        self.e.kind="delivery"
        self.e.save()
        self.assertEqual(self.post().status_code,403)
    def test_wrong_transaction(self):
        self.e.commercial_transaction=CommercialTransaction.objects.create(organization=self.o,reference="other",amount_cents=100)
        self.e.save()
        self.assertEqual(self.post().status_code,404)
    def test_viewer(self):
        self.m.role="viewer"
        self.m.save()
        self.assertEqual(self.post().status_code,403)
    def test_revoked(self):
        from django.utils import timezone
        self.i.revoked_at=timezone.now()
        self.i.save()
        self.assertEqual(self.post().status_code,409)
    def test_candidate(self):
        from datetime import datetime,timezone
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from .models import InstitutionalKey
        from .dossier_snapshots import canonical,digest
        key=Ed25519PrivateKey.generate()
        InstitutionalKey.objects.create(integration=self.i,public_key=key.public_key().public_bytes_raw().hex())
        p={"schema":"pixshield.institutional.exchange.v1","organization_id":str(self.o.pk),"integration_id":str(self.i.pk),"transaction_id":str(self.tx.pk),"issued_at":datetime.now(timezone.utc).isoformat(),"record":{"event_id":"event","kind":"payment","source_reference":"receipt","content_sha256":"a"*64}}
        receipt=InstitutionalReceipt.objects.create(integration=self.i,event_id="event",envelope=p,sha256=digest(p),signature=key.sign(canonical(p).encode("ascii")).hex())
        url=self.url+self.post().json()["id"]+"/candidate/"
        r=self.client.post(url,{"receipt_id":str(receipt.pk)},content_type="application/json")
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()["status"],"candidate_linked")
        self.assertFalse(r.json()["response_authenticated_as_request_reply"])
        receipt.signature="0"*128
        receipt.save()
        self.assertEqual(self.client.post(url,{"receipt_id":str(receipt.pk)},content_type="application/json").status_code,409)

from datetime import datetime,timezone,timedelta
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,InstitutionalIntegration,CommercialTransaction,InstitutionalReceipt,TransactionEvidence
from .institutional_protocol import normalize
from .dossier_snapshots import canonical

class InstitutionalExchangeTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="exchange")
        self.o=Organization.objects.create(name="A")
        self.m=Membership.objects.create(organization=self.o,user=self.u,role="owner")
        self.i=InstitutionalIntegration.objects.create(organization=self.o,actor=self.u,reference="bank",institution_type="bank",scopes=["payment"])
        self.tx=CommercialTransaction.objects.create(organization=self.o,reference="tx",amount_cents=100)
        self.client.force_login(self.u)
        self.base=f"/api/organizations/{self.o.pk}/institutional-integrations/{self.i.pk}/"
        self.key=Ed25519PrivateKey.generate()
        self.pub=self.key.public_key().public_bytes_raw().hex()
        self.assertEqual(self.client.post(self.base+"key/",{"public_key":self.pub},content_type="application/json").status_code,201)
    def payload(self,age=0,amount="100"):
        stamp=(datetime.now(timezone.utc)-timedelta(seconds=age)).isoformat(timespec="microseconds")
        record={"schema":"pixshield.institutional.evidence.v1","event_id":"event","transaction_reference":"tx","kind":"payment","source_reference":"receipt","content_sha256":"a"*64,"occurred_at":"2026-01-01T00:00:00Z","amount_cents":amount,"currency":"BRL"}
        envelope={"schema":"pixshield.institutional.exchange.v1","organization_id":str(self.o.pk),"integration_id":str(self.i.pk),"transaction_id":str(self.tx.pk),"issued_at":stamp,"record":normalize(record)}
        return {"record":record,"issued_at":stamp,"signature":self.key.sign(canonical(envelope).encode("ascii")).hex()}
    def send(self,p):
        return self.client.post(self.base+"evidence/receive/",p,content_type="application/json")
    def test_quarantine(self):
        r=self.send(self.payload())
        self.assertEqual(r.status_code,201)
        self.assertEqual(r.json()["status"],"quarantined")
        self.assertFalse(r.json()["external_authorization_verified"])
        self.assertEqual(TransactionEvidence.objects.count(),0)
    def test_replay(self):
        p=self.payload()
        self.assertEqual(self.send(p).status_code,201)
        self.assertEqual(self.send(p).status_code,200)
        self.assertEqual(InstitutionalReceipt.objects.count(),1)
    def test_conflict(self):
        self.send(self.payload())
        self.assertEqual(self.send(self.payload(amount="200")).status_code,409)
    def test_tamper(self):
        p=self.payload()
        p["record"]["amount_cents"]="200"
        self.assertEqual(self.send(p).status_code,403)
    def test_expired(self):
        self.assertEqual(self.send(self.payload(age=301)).status_code,409)
    def test_revoked(self):
        self.i.revoked_at=datetime.now(timezone.utc)
        self.i.save()
        self.assertEqual(self.send(self.payload()).status_code,409)
    def test_viewer(self):
        self.m.role="viewer"
        self.m.save()
        self.assertEqual(self.send(self.payload()).status_code,403)
    def test_key_conflict(self):
        self.assertEqual(self.client.post(self.base+"key/",{"public_key":Ed25519PrivateKey.generate().public_key().public_bytes_raw().hex()},content_type="application/json").status_code,409)

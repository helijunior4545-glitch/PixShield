from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,InstitutionalIntegration,CommercialTransaction,TransactionEvidence
from .dossier_snapshots import digest

class InstitutionalProtocolTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="protocol")
        self.o=Organization.objects.create(name="A")
        self.m=Membership.objects.create(organization=self.o,user=self.u,role="owner")
        self.i=InstitutionalIntegration.objects.create(organization=self.o,actor=self.u,reference="bank",institution_type="bank",scopes=["payment"])
        self.tx=CommercialTransaction.objects.create(organization=self.o,reference="tx",amount_cents=100)
        self.client.force_login(self.u)
        self.url=f"/api/organizations/{self.o.pk}/institutional-integrations/{self.i.pk}/evidence/preview/"
        self.data={"schema":"pixshield.institutional.evidence.v1","event_id":"event","transaction_reference":"tx","kind":"payment","source_reference":"receipt","content_sha256":"a"*64,"occurred_at":"2026-01-01T00:00:00+00:00","amount_cents":"9223372036854775807","currency":"BRL"}
    def post(self,**changes):
        return self.client.post(self.url,{**self.data,**changes},content_type="application/json")
    def test_preview_exact(self):
        r=self.post()
        self.assertEqual(r.status_code,200)
        d=r.json()
        self.assertEqual(d["envelope"]["record"]["amount_cents"],self.data["amount_cents"])
        self.assertEqual(d["sha256"],digest(d["envelope"]))
        self.assertFalse(d["persisted"])
        self.assertFalse(d["source_authenticated"])
        self.assertEqual(TransactionEvidence.objects.count(),0)
    def test_stable_digest(self):
        self.assertEqual(self.post().json()["sha256"],self.post(occurred_at="2025-12-31T21:00:00-03:00").json()["sha256"])
    def test_amount(self):
        for value in (100,True,"0","01","9223372036854775808",None):
            self.assertEqual(self.post(amount_cents=value).status_code,400)
    def test_invalid_fields(self):
        for change in ({"currency":"USD"},{"content_sha256":"x"*64},{"occurred_at":"2026-01-01"},{"occurred_at":"2999-01-01T00:00:00Z"},{"extra":True}):
            self.assertEqual(self.post(**change).status_code,400)
    def test_scope(self):
        self.assertEqual(self.post(kind="refund").status_code,403)
    def test_transaction(self):
        self.assertEqual(self.post(transaction_reference="foreign").status_code,404)
    def test_revoked(self):
        from django.utils import timezone
        self.i.revoked_at=timezone.now()
        self.i.save()
        self.assertEqual(self.post().status_code,409)
    def test_viewer(self):
        self.m.role="viewer"
        self.m.save()
        self.assertEqual(self.post().status_code,403)
    def test_foreign(self):
        other=Organization.objects.create(name="B")
        Membership.objects.create(organization=other,user=self.u,role="owner")
        self.url=self.url.replace(str(self.o.pk),str(other.pk))
        self.assertEqual(self.post().status_code,404)

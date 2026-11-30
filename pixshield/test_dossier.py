from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,FinancialDispute

class DossierTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="dossier")
        self.o=Organization.objects.create(name="A")
        self.m=Membership.objects.create(organization=self.o,user=self.u,role="owner")
        self.tx=CommercialTransaction.objects.create(organization=self.o,reference="a",amount_cents=10000)
        self.d=FinancialDispute.objects.create(commercial_transaction=self.tx,actor=self.u,reference="claim",claimant="buyer",reason="non_delivery",amount_cents=100)
        self.url=f"/api/organizations/{self.o.pk}/commercial-transactions/{self.tx.pk}/disputes/{self.d.pk}/dossier/"
        self.client.force_login(self.u)
    def test_structure(self):
        r=self.client.get(self.url)
        self.assertEqual(r.status_code,200)
        d=r.json()
        self.assertEqual(d["schema"],"pixshield.investigation.dossier.v1")
        self.assertEqual(d["claim"]["amount_cents"],"100")
        self.assertEqual(d["analysis"]["dispute_id"],str(self.d.pk))
        self.assertIn("human_review",[t["id"] for t in d["suggested_plan"]["tasks"]])
        self.assertTrue(d["coverage"]["contradiction_engines_included"])
        self.assertFalse(d["signed"])
        self.assertEqual(d["conclusion"],"inconclusive")
    def test_read_only(self):
        self.assertIn("no-store",self.client.get(self.url)["Cache-Control"])
        self.assertEqual(self.client.post(self.url,{}).status_code,405)
    def test_revoked(self):
        self.m.delete()
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_foreign(self):
        o=Organization.objects.create(name="B")
        Membership.objects.create(organization=o,user=self.u,role="owner")
        self.assertEqual(self.client.get(self.url.replace(str(self.o.pk),str(o.pk))).status_code,404)
    def test_wrong_transaction(self):
        tx=CommercialTransaction.objects.create(organization=self.o,reference="b",amount_cents=100)
        self.assertEqual(self.client.get(self.url.replace(str(self.tx.pk),str(tx.pk))).status_code,404)
    def test_exact_claim_amount(self):
        self.tx.amount_cents=9007199254740993
        self.tx.save(update_fields=["amount_cents"])
        self.d.amount_cents=9007199254740993
        self.d.save(update_fields=["amount_cents"])
        self.assertEqual(self.client.get(self.url).json()["claim"]["amount_cents"],"9007199254740993")

    def test_five_engines(self):
        d=self.client.get(self.url).json()
        self.assertEqual(set(d["contradictions"]),{"temporal","financial","reuse","source","manipulation"})
        for engine in d["contradictions"].values():
            self.assertEqual(engine["conclusion"],"inconclusive")
            self.assertEqual(engine["funds_action"],"none")
    def test_real_integrity_conflict(self):
        from .models import TransactionEvidence
        from .evidence_integrity import record_digest
        i=TransactionEvidence.objects.create(commercial_transaction=self.tx,actor=self.u,kind="payment",source_reference="p",content_sha256="a"*64)
        i.record_sha256=record_digest(i)
        i.save(update_fields=["record_sha256"])
        TransactionEvidence.objects.filter(pk=i.pk).update(content_sha256="b"*64)
        d=self.client.get(self.url).json()
        self.assertEqual(d["contradictions"]["manipulation"]["review_signals"][0]["evidence_ids"],[str(i.pk)])
        self.assertEqual(d["contradictions"]["temporal"]["excluded"][0]["id"],str(i.pk))
    def test_reuse_scope_and_truncation(self):
        from unittest.mock import patch
        from .models import TransactionEvidence
        from .evidence_integrity import record_digest
        other=CommercialTransaction.objects.create(organization=self.o,reference="other",amount_cents=100)
        for tx in (self.tx,other):
            i=TransactionEvidence.objects.create(commercial_transaction=tx,actor=self.u,kind="payment",source_reference="p",content_sha256="a"*64)
            i.record_sha256=record_digest(i)
            i.save(update_fields=["record_sha256"])
        d=self.client.get(self.url).json()
        self.assertEqual(d["contradictions"]["reuse"]["review_signals"][0]["matches"][0]["transaction_id"],str(other.pk))
        with patch("pixshield.evidence_reuse.MATCH_LIMIT",0):
            d=self.client.get(self.url).json()
        self.assertTrue(d["coverage"]["truncated"])
        self.assertTrue(d["coverage"]["contradiction_plan_included"])

    def capture(self):
        return self.client.post(self.url+"snapshots/",{"action":"capture"},content_type="application/json")
    def test_snapshot_history(self):
        a=self.capture()
        self.assertEqual(a.status_code,201)
        self.d.amount_cents=200
        self.d.save(update_fields=["amount_cents"])
        b=self.capture().json()
        self.assertEqual(b["version"],2)
        old=self.client.get(self.url+"snapshots/"+a.json()["id"]+"/").json()
        self.assertEqual(old["payload"]["claim"]["amount_cents"],"100")
        self.assertEqual(b["payload"]["claim"]["amount_cents"],"200")
    def test_snapshot_tamper(self):
        from .models import DossierSnapshot
        a=self.capture().json()
        DossierSnapshot.objects.filter(pk=a["id"]).update(payload={})
        r=self.client.get(self.url+"snapshots/"+a["id"]+"/")
        self.assertEqual(r.status_code,409)
        self.assertNotIn("payload",r.json())
    def test_snapshot_precision(self):
        self.tx.amount_cents=9007199254740993
        self.tx.save(update_fields=["amount_cents"])
        a=self.capture().json()
        self.assertEqual(a["payload"]["analysis"]["reconciliation"]["order_amount_cents"],"9007199254740993")
    def test_snapshot_revocation(self):
        a=self.capture().json()
        self.m.delete()
        self.assertEqual(self.client.get(self.url+"snapshots/"+a["id"]+"/").status_code,404)
    def test_snapshot_read_only_detail(self):
        a=self.capture().json()
        self.assertEqual(self.client.post(self.url+"snapshots/"+a["id"]+"/",{}).status_code,405)
    def test_snapshot_list(self):
        self.capture()
        self.capture()
        self.assertEqual([x["version"] for x in self.client.get(self.url+"snapshots/").json()["snapshots"]],[2,1])

    def export_url(self,format):
        a=self.capture().json()
        return self.url+"snapshots/"+a["id"]+"/export/"+format+"/",a
    def test_export_json(self):
        from .dossier_snapshots import digest
        url,a=self.export_url("json")
        r=self.client.get(url)
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()["payload"],a["payload"])
        self.assertEqual(digest(r.json()["payload"]),a["sha256"])
        self.assertIn("attachment",r["Content-Disposition"])
        self.assertIn("no-store",r["Cache-Control"])
    def test_export_pdf(self):
        url,a=self.export_url("pdf")
        r=self.client.get(url)
        self.assertEqual(r.status_code,200)
        self.assertEqual(r["Content-Type"],"application/pdf")
        self.assertTrue(r.content.startswith(b"%PDF-"))
        self.assertIn(b"%%EOF",r.content[-32:])
    def test_export_tamper(self):
        from .models import DossierSnapshot
        url,a=self.export_url("pdf")
        DossierSnapshot.objects.filter(pk=a["id"]).update(payload={})
        self.assertEqual(self.client.get(url).status_code,409)
        self.assertEqual(self.client.get(url.replace("/pdf/","/json/")).status_code,409)
    def test_export_revoked(self):
        url,a=self.export_url("json")
        self.m.delete()
        self.assertEqual(self.client.get(url).status_code,404)
    def test_export_foreign_scope(self):
        url,a=self.export_url("json")
        o=Organization.objects.create(name="Other")
        Membership.objects.create(organization=o,user=self.u,role="owner")
        self.assertEqual(self.client.get(url.replace(str(self.o.pk),str(o.pk))).status_code,404)
    def test_export_invalid_format(self):
        url,a=self.export_url("html")
        self.assertEqual(self.client.get(url).status_code,404)

    def test_viewer_cannot_capture(self):
        self.m.role="viewer"
        self.m.save(update_fields=["role"])
        self.assertEqual(self.capture().status_code,403)
    def test_export_wrong_transaction(self):
        url,a=self.export_url("pdf")
        other=CommercialTransaction.objects.create(organization=self.o,reference="other",amount_cents=100)
        self.assertEqual(self.client.get(url.replace(str(self.tx.pk),str(other.pk))).status_code,404)
    def test_export_large_manifest(self):
        from .models import TransactionEvidence
        TransactionEvidence.objects.bulk_create([TransactionEvidence(commercial_transaction=self.tx,actor=self.u,kind="payment",source_reference="long-"+str(i),content_sha256="a"*64) for i in range(100)])
        url,a=self.export_url("pdf")
        self.assertEqual(len(a["payload"]["manifest"]["evidence"]),100)
        r=self.client.get(url)
        self.assertEqual(r.status_code,200)
        self.assertTrue(r.content.startswith(b"%PDF-"))

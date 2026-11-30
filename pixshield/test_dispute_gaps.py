from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,FinancialDispute,TransactionEvidence
from .dispute_analysis import build_analysis
from .dispute_gaps import plan

class DisputeGapTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="gap-owner")
        self.org=Organization.objects.create(name="A")
        self.member=Membership.objects.create(organization=self.org,user=self.user,role="owner")
        self.tx=CommercialTransaction.objects.create(organization=self.org,reference="a",amount_cents=10000000)
        self.d=FinancialDispute.objects.create(commercial_transaction=self.tx,actor=self.user,reference="d",claimant="buyer",reason="non_delivery",amount_cents=10000)
        self.url=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.tx.pk}/disputes/{self.d.pk}/gaps/"
        self.client.force_login(self.user)
    def result(self):
        r=self.client.get(self.url)
        self.assertEqual(r.status_code,200)
        return r.json()
    def test_parallel(self):
        r=self.result()
        self.assertIn("collect:payment",r["parallel_waves"][0])
        self.assertIn("collect:delivery",r["parallel_waves"][0])
        self.assertEqual(r["parallel_waves"][-1],["human_review"])
    def test_dependencies(self):
        r=self.result()
        levels={key:i for i,wave in enumerate(r["parallel_waves"]) for key in wave}
        for task in r["tasks"]:
            for dep in task["depends_on"]:
                self.assertLess(levels[dep],levels[task["id"]])
    def test_unsealed(self):
        TransactionEvidence.objects.create(commercial_transaction=self.tx,actor=self.user,kind="payment",source_reference="p",content_sha256="a"*64)
        tasks={t["id"]:t for t in self.result()["tasks"]}
        self.assertIn("review_unsealed:payment",tasks["verify:payment"]["depends_on"])
    def test_truncated(self):
        a=build_analysis(self.d)
        a["truncated"]=True
        r=plan(a)
        self.assertEqual(r["parallel_waves"][0],["expand_scope"])
    def test_symmetry(self):
        before=self.result()
        self.d.claimant="seller"
        self.d.amount_cents=10000000
        self.d.save()
        self.assertEqual(before,self.result())
    def test_no_execution(self):
        r=self.result()
        self.assertEqual(r["execution"],"not_started")
        self.assertEqual(r["funds_action"],"none")
        self.assertEqual(r["conclusion"],"inconclusive")
    def test_revoked(self):
        self.member.delete()
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_viewer(self):
        self.member.role="viewer"
        self.member.save()
        self.assertEqual(self.client.get(self.url).status_code,200)
        self.assertEqual(self.client.post(self.url,{}).status_code,405)
    def test_cache(self):
        self.assertIn("no-store",self.client.get(self.url)["Cache-Control"])

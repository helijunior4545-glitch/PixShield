from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless
from django.db import connection,connections
from django.test import TransactionTestCase,Client
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,FinancialDispute,DisputeWorkflow,DossierSnapshot

@skipUnless(connection.vendor=="postgresql","Requires PostgreSQL row locks")
class DisputeConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="parallel-dispute")
        o=Organization.objects.create(name="Parallel")
        Membership.objects.create(organization=o,user=self.u,role="owner")
        tx=CommercialTransaction.objects.create(organization=o,reference="a",amount_cents=100)
        d=FinancialDispute.objects.create(commercial_transaction=tx,actor=self.u,reference="d",claimant="buyer",reason="non_delivery",amount_cents=100)
        self.url=f"/api/organizations/{o.pk}/commercial-transactions/{tx.pk}/disputes/{d.pk}/workflow/"
        self.client.force_login(self.u)
    def parallel(self,data):
        barrier=Barrier(4)
        def run(_):
            try:
                c=Client()
                c.force_login(get_user_model().objects.get(pk=self.u.pk))
                barrier.wait(timeout=30)
                return c.post(self.url,data,content_type="application/json").status_code
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=4) as pool:
            return sorted(pool.map(run,range(4)))
    def test_initialize_race(self):
        self.assertEqual(self.parallel({"action":"initialize"}),[200,200,200,201])
        self.assertEqual(DisputeWorkflow.objects.count(),1)
    def test_completion_race(self):
        self.client.post(self.url,{"action":"initialize"},content_type="application/json")
        self.client.post(self.url,{"action":"assign","task_id":"collect:payment","assignee_id":self.u.pk},content_type="application/json")
        self.assertEqual(self.parallel({"action":"complete","task_id":"collect:payment","note":"reviewed"}),[200,409,409,409])
        self.assertEqual(DisputeWorkflow.objects.get().tasks["collect:payment"]["status"],"completed")

    def test_snapshot_capture_race(self):
        from .dossier_snapshots import digest
        self.url=self.url.replace("/workflow/","/dossier/snapshots/")
        self.assertEqual(self.parallel({"action":"capture"}),[201,201,201,201])
        rows=list(DossierSnapshot.objects.order_by("version"))
        self.assertEqual([r.version for r in rows],[1,2,3,4])
        self.assertTrue(all(r.sha256==digest(r.payload) for r in rows))

from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,FinancialDispute,DisputeWorkflow

class DisputeWorkflowTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="workflow-owner")
        self.o=Organization.objects.create(name="A")
        self.m=Membership.objects.create(organization=self.o,user=self.u,role="owner")
        tx=CommercialTransaction.objects.create(organization=self.o,reference="a",amount_cents=100)
        d=FinancialDispute.objects.create(commercial_transaction=tx,actor=self.u,reference="d",claimant="buyer",reason="non_delivery",amount_cents=100)
        self.url=f"/api/organizations/{self.o.pk}/commercial-transactions/{tx.pk}/disputes/{d.pk}/workflow/"
        self.client.force_login(self.u)
    def post(self,action,**kw):
        return self.client.post(self.url,{"action":action,**kw},content_type="application/json")
    def test_initialize(self):
        self.assertEqual(self.post("initialize").status_code,201)
        self.assertEqual(self.post("initialize").status_code,200)
        self.assertEqual(DisputeWorkflow.objects.count(),1)
    def test_dependency(self):
        self.post("initialize")
        self.post("assign",task_id="verify:payment",assignee_id=self.u.pk)
        self.assertEqual(self.post("complete",task_id="verify:payment",note="reviewed").status_code,409)
    def test_complete(self):
        self.post("initialize")
        self.post("assign",task_id="collect:payment",assignee_id=self.u.pk)
        r=self.post("complete",task_id="collect:payment",note="reviewed")
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()["funds_action"],"none")
        self.assertEqual(self.post("complete",task_id="collect:payment",note="again").status_code,409)
    def test_unassigned(self):
        self.post("initialize")
        self.assertEqual(self.post("complete",task_id="collect:payment",note="reviewed").status_code,403)
    def test_foreign_assignee(self):
        self.post("initialize")
        u=get_user_model().objects.create_user(username="foreign")
        self.assertEqual(self.post("assign",task_id="collect:payment",assignee_id=u.pk).status_code,400)
    def test_viewer(self):
        self.m.role="viewer"
        self.m.save()
        self.assertEqual(self.post("initialize").status_code,403)
        self.assertEqual(self.client.get(self.url).status_code,200)
    def test_revoked(self):
        self.m.delete()
        self.assertEqual(self.post("initialize").status_code,404)
    def test_note(self):
        self.post("initialize")
        self.assertEqual(self.post("complete",task_id="collect:payment",note=" ").status_code,400)

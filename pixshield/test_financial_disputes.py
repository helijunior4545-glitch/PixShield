from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,FinancialDispute,AuditEvent

class FinancialDisputeTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="dispute-owner")
        self.org=Organization.objects.create(name="Dispute org")
        self.member=Membership.objects.create(organization=self.org,user=self.user,role="owner")
        self.tx=CommercialTransaction.objects.create(organization=self.org,reference="tx",amount_cents=10000000)
        self.url=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.tx.pk}/disputes/"
        self.client.force_login(self.user)
        self.data={"reference":"claim-1","claimant":"buyer","reason":"non_delivery","amount_cents":10000}
    def post(self,**changes):
        return self.client.post(self.url,{**self.data,**changes},content_type="application/json")
    def test_create(self):
        r=self.post()
        self.assertEqual(r.status_code,201)
        self.assertEqual(r.json()["conclusion"],"inconclusive")
        self.assertEqual(r.json()["funds_action"],"none")
        self.assertEqual(r.json()["claimant_identity"],"unverified")
        self.assertEqual(AuditEvent.objects.filter(action="dispute.register").count(),1)
    def test_retry(self):
        self.assertEqual(self.post().status_code,201)
        self.assertEqual(self.post().status_code,200)
        self.assertEqual(FinancialDispute.objects.count(),1)
        self.assertEqual(AuditEvent.objects.filter(action="dispute.register").count(),1)
    def test_conflict(self):
        self.post()
        self.assertEqual(self.post(claimant="seller").status_code,409)
    def test_amount(self):
        for amount in [0,-1,True,1.5,"100",10000001,2**63]:
            self.assertEqual(self.post(amount_cents=amount).status_code,400)
    def test_enums(self):
        self.assertEqual(self.post(claimant="bank").status_code,400)
        self.assertEqual(self.post(reason="fraud_proven").status_code,400)
    def test_symmetry(self):
        for n,party in enumerate(["buyer","seller","unknown"]):
            for amount in [10000,10000000]:
                r=self.post(reference=f"{n}-{amount}",claimant=party,amount_cents=amount)
                self.assertEqual(r.status_code,201)
                self.assertEqual(r.json()["conclusion"],"inconclusive")
                self.assertEqual(r.json()["funds_action"],"none")
    def test_viewer(self):
        self.post()
        self.member.role="viewer"
        self.member.save()
        self.assertEqual(self.post().status_code,403)
        self.assertEqual(len(self.client.get(self.url).json()["disputes"]),1)
    def test_foreign(self):
        foreign=Organization.objects.create(name="Foreign")
        tx=CommercialTransaction.objects.create(organization=foreign,reference="foreign",amount_cents=100)
        url=f"/api/organizations/{self.org.pk}/commercial-transactions/{tx.pk}/disputes/"
        self.assertEqual(self.client.get(url).status_code,404)
        self.assertEqual(self.client.post(url,self.data,content_type="application/json").status_code,404)
    def test_revoked(self):
        self.member.delete()
        self.assertEqual(self.post().status_code,404)
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_anonymous(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code,401)
    def test_cache(self):
        self.assertIn("no-store",self.client.get(self.url)["Cache-Control"])

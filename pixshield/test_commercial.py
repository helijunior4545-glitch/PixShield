from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization, Membership, CommercialTransaction, TransactionEvidence, AuditEvent

class CommercialTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="commercial")
        self.org=Organization.objects.create(name="A")
        self.other=Organization.objects.create(name="B")
        Membership.objects.create(user=self.user,organization=self.org,role="analyst")
        self.client.force_login(self.user)
        self.url=f"/api/organizations/{self.org.pk}/commercial-transactions/"
        self.data={"reference":"order-1","amount_cents":10000}
    def post(self,url,data):
        return self.client.post(url,data,content_type="application/json")
    def create(self):
        response=self.post(self.url,self.data)
        self.assertEqual(response.status_code,201)
        return self.url+response.json()["id"]+"/evidence/"
    def test_create(self):
        self.create()
        self.assertEqual(CommercialTransaction.objects.count(),1)
        self.assertEqual(AuditEvent.objects.filter(action="commercial.create").count(),1)
    def test_idempotency(self):
        self.create()
        self.assertEqual(self.post(self.url,self.data).status_code,200)
        self.assertEqual(self.post(self.url,{**self.data,"amount_cents":2}).status_code,409)
    def test_amount_validation(self):
        for amount in (True,0,-1,1.5,2**63):
            self.assertEqual(self.post(self.url,{**self.data,"amount_cents":amount}).status_code,400)
    def test_equal_criteria(self):
        for amount in (10000,10000000):
            self.assertEqual(self.post(self.url,{"reference":str(amount),"amount_cents":amount}).status_code,201)
    def test_evidence(self):
        url=self.create()
        self.assertEqual(self.post(url,{"kind":"delivery","source_reference":"shipment-1","content_sha256":"a"*64}).json()["verification"],"unverified")
        self.assertEqual(TransactionEvidence.objects.count(),1)
        self.assertEqual(self.client.get(url).json()["verification"],"unverified")
    def test_invalid_digest(self):
        url=self.create()
        self.assertEqual(self.post(url,{"kind":"delivery","source_reference":"shipment-1","content_sha256":"bad"}).status_code,400)
    def test_cross_tenant(self):
        row=CommercialTransaction.objects.create(organization=self.other,reference="foreign",amount_cents=1)
        self.assertEqual(self.client.get(self.url+str(row.pk)+"/evidence/").status_code,404)
        self.assertEqual(self.client.get(f"/api/organizations/{self.other.pk}/commercial-transactions/").status_code,404)
    def test_viewer(self):
        Membership.objects.filter(user=self.user).update(role="viewer")
        self.assertEqual(self.post(self.url,self.data).status_code,403)
    def test_anonymous(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code,401)
    def test_no_cache(self):
        self.assertIn("no-store",self.client.get(self.url)["Cache-Control"])

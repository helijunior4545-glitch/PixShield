from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,CommercialTransaction,PartyDeclaration,AuditEvent

class DeclarationTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="declarations")
        self.org=Organization.objects.create(name="A")
        Membership.objects.create(user=self.user,organization=self.org,role="analyst")
        self.client.force_login(self.user)
        self.row=CommercialTransaction.objects.create(organization=self.org,reference="one",amount_cents=10000)
        self.url=f"/api/organizations/{self.org.pk}/commercial-transactions/{self.row.pk}/declarations/"
    def post(self,**extra):
        return self.client.post(self.url,{"reference":"a","party":"buyer","topic":"delivery_received","position":"deny",**extra},content_type="application/json")
    def topic(self):
        return next(t for t in self.client.get(self.url).json()["topics"] if t["topic"]=="delivery_received")
    def test_attribution(self):
        response=self.post()
        self.assertEqual(response.status_code,201)
        self.assertEqual(response.json()["party_identity"],"unverified")
        self.assertTrue(AuditEvent.objects.filter(action="party.declaration").exists())
    def test_conflict(self):
        self.post()
        self.post(reference="b",party="seller",position="affirm")
        self.assertTrue(self.topic()["cross_party_conflict"])
    def test_reverse_conflict(self):
        self.post(position="affirm")
        self.post(reference="b",party="seller",position="deny")
        self.assertTrue(self.topic()["cross_party_conflict"])
    def test_internal(self):
        self.post()
        self.post(reference="b",position="affirm")
        self.assertEqual(self.topic()["internal_conflict_parties"],["buyer"])
    def test_missing(self):
        self.post()
        self.assertEqual(self.topic()["missing_parties"],["seller"])
    def test_retry(self):
        self.post()
        self.assertEqual(self.post().status_code,200)
        self.assertEqual(self.post(position="affirm").status_code,409)
        self.assertEqual(PartyDeclaration.objects.count(),1)
    def test_agreement_not_proof(self):
        self.post()
        self.post(reference="b",party="seller")
        self.assertFalse(self.topic()["cross_party_conflict"])
        self.assertEqual(self.client.get(self.url).json()["conclusion"],"inconclusive")
    def test_invalid(self):
        self.assertEqual(self.post(party="bank").status_code,400)
        self.assertEqual(self.post(position="verified").status_code,400)
    def test_viewer(self):
        Membership.objects.update(role="viewer")
        self.assertEqual(self.post().status_code,403)
        self.assertEqual(self.client.get(self.url).status_code,200)
    def test_cross_tenant(self):
        Membership.objects.all().delete()
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_no_cache(self):
        self.assertIn("no-store",self.client.get(self.url)["Cache-Control"])

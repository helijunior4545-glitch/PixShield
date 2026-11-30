from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization,Membership,AuditEvent

class InstitutionalRegistryTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="institution")
        self.o=Organization.objects.create(name="Institution test")
        self.m=Membership.objects.create(organization=self.o,user=self.u,role="owner")
        self.client.force_login(self.u)
        self.url=f"/api/organizations/{self.o.pk}/institutional-integrations/"
        self.data={"reference":"bank-a","institution_type":"bank","requested_scopes":["payment","refund"]}
    def post(self,data=None):
        return self.client.post(self.url,self.data if data is None else data,content_type="application/json")
    def test_registration_no_trust(self):
        r=self.post()
        self.assertEqual(r.status_code,201)
        self.assertEqual(r.json()["effective_scopes"],[])
        self.assertFalse(r.json()["connected"])
        self.assertFalse(r.json()["identity_verified"])
        self.assertFalse(r.json()["external_authorization_verified"])
    def test_idempotent(self):
        self.assertEqual(self.post().status_code,201)
        self.assertEqual(self.post().status_code,200)
        self.assertEqual(AuditEvent.objects.filter(action="institution.register").count(),1)
    def test_conflict(self):
        self.post()
        self.assertEqual(self.post({**self.data,"requested_scopes":["payment"]}).status_code,409)
    def test_invalid_scope(self):
        for scopes in (["delivery"],["payment","payment"],[],[{}]):
            self.assertEqual(self.post({**self.data,"requested_scopes":scopes}).status_code,400)
    def test_no_extra_fields(self):
        self.assertEqual(self.post({**self.data,"connected":True}).status_code,400)
    def test_owner_only(self):
        for role in ("viewer","analyst"):
            self.m.role=role
            self.m.save(update_fields=["role"])
            self.assertEqual(self.post().status_code,403)
            self.assertEqual(self.client.get(self.url).status_code,200)
    def test_revoke(self):
        row=self.post().json()
        url=self.url+row["id"]+"/revoke/"
        for _ in range(2):
            self.assertEqual(self.client.post(url).json()["status"],"revoked")
        self.assertEqual(self.post().status_code,409)
        self.assertEqual(AuditEvent.objects.filter(action="institution.revoke").count(),1)
    def test_foreign_scope(self):
        row=self.post().json()
        other=Organization.objects.create(name="Other")
        Membership.objects.create(organization=other,user=self.u,role="owner")
        url=self.url.replace(str(self.o.pk),str(other.pk))
        self.assertEqual(self.client.get(url).json()["integrations"],[])
        self.assertEqual(self.client.post(url+row["id"]+"/revoke/").status_code,404)
    def test_revoked_membership(self):
        self.m.delete()
        self.assertEqual(self.client.get(self.url).status_code,404)
    def test_anonymous(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code,401)
    def test_cache(self):
        self.assertIn("no-store",self.client.get(self.url)["Cache-Control"])

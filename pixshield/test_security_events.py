import json
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from .models import Organization, Membership, IntegrationKey, SecurityEvent, OrganizationQuota
from .integration import digest

class SecurityEventTests(TestCase):
    def setUp(self):
        self.org=Organization.objects.create(name="Security")
        self.user=get_user_model().objects.create_user(username="security-owner")
        Membership.objects.create(organization=self.org,user=self.user,role="owner")
        self.client.force_login(self.user)
        self.token="ps_"+"a"*43
        self.key=IntegrationKey.objects.create(organization=self.org,label="Synthetic",digest=digest(self.token))
        self.url=f"/api/organizations/{self.org.pk}/security-events/"

    def call(self):
        return self.client.post("/api/v1/analyze/",json.dumps({"message":"Synthetic"}),content_type="application/json",HTTP_AUTHORIZATION="Bearer "+self.token)

    def test_expired(self):
        self.key.expires_at=timezone.now()-timedelta(days=1)
        self.key.save()
        self.assertEqual(self.call().status_code,401)
        self.assertTrue(SecurityEvent.objects.filter(kind="credential.expired").exists())

    def test_revoked(self):
        self.key.active=False
        self.key.save()
        self.assertEqual(self.call().status_code,401)
        self.assertTrue(SecurityEvent.objects.filter(kind="credential.revoked_attempt").exists())

    def test_aggregate(self):
        from unittest.mock import patch
        now=timezone.now()
        self.key.window_start=now
        self.key.window_count=60
        self.key.save()
        with patch("pixshield.security_events.timezone.now",return_value=now):
            self.assertEqual(self.call().status_code,429)
            self.assertEqual(self.call().status_code,429)
        self.assertEqual(SecurityEvent.objects.get(kind="quota.credential").count,2)

    def test_org_quota(self):
        OrganizationQuota.objects.create(organization=self.org,window_start=timezone.now(),window_count=300)
        self.assertEqual(self.call().status_code,429)
        self.assertTrue(SecurityEvent.objects.filter(kind="quota.organization").exists())

    def test_listing(self):
        from .security_events import record
        record(self.key,"credential.issued","info")
        record(self.key,"quota.organization","high")
        response=self.client.get(self.url,{"severity":"high"})
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(response.json()["events"]),1)
        self.assertNotContains(response,self.token)
        self.assertNotContains(response,self.key.digest)

    def test_foreign(self):
        other=Organization.objects.create(name="Other")
        self.assertEqual(self.client.get(f"/api/organizations/{other.pk}/security-events/").status_code,404)

    def test_viewer(self):
        Membership.objects.filter(organization=self.org,user=self.user).update(role="viewer")
        self.assertEqual(self.client.get(self.url).status_code,403)

    def test_anonymous(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code,401)

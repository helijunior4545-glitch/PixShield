import json
from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from .models import Organization, OrganizationQuota, IntegrationKey
from .integration import digest

class OrganizationQuotaTests(TestCase):
    def setUp(self):
        self.org=Organization.objects.create(name="Quota")
        self.token="ps_"+"a"*43
        self.key=IntegrationKey.objects.create(organization=self.org,label="Synthetic",digest=digest(self.token))

    def call(self,token=None):
        return self.client.post("/api/v1/analyze/",json.dumps({"message":"Synthetic"}),content_type="application/json",HTTP_AUTHORIZATION="Bearer "+(token or self.token))

    def quota(self,count,start=None):
        return OrganizationQuota.objects.create(organization=self.org,window_count=count,window_start=start or timezone.now())

    def test_aggregate(self):
        self.quota(299)
        self.assertEqual(self.call().status_code,200)
        token="ps_"+"b"*43
        IntegrationKey.objects.create(organization=self.org,label="Second",digest=digest(token))
        self.assertEqual(self.call(token).status_code,429)

    def test_reset(self):
        self.quota(300,timezone.now()-timedelta(minutes=2))
        self.assertEqual(self.call().status_code,200)
        self.assertEqual(OrganizationQuota.objects.get(organization=self.org).window_count,1)

    def test_isolation(self):
        self.quota(300)
        other=Organization.objects.create(name="Other")
        token="ps_"+"c"*43
        IntegrationKey.objects.create(organization=other,label="Other",digest=digest(token))
        self.assertEqual(self.call(token).status_code,200)
        self.assertEqual(self.call().status_code,429)

    def test_rejected_not_counted(self):
        self.quota(300)
        self.assertEqual(self.call().status_code,429)
        self.key.refresh_from_db()
        self.assertEqual(self.key.total_requests,0)

    def test_invalid_not_counted(self):
        self.assertEqual(self.call("ps_"+"z"*43).status_code,401)
        self.assertFalse(OrganizationQuota.objects.exists())

    def test_individual_limit(self):
        self.quota(10)
        self.key.window_start=timezone.now()
        self.key.window_count=60
        self.key.save()
        self.assertEqual(self.call().status_code,429)
        self.assertEqual(OrganizationQuota.objects.get(organization=self.org).window_count,10)

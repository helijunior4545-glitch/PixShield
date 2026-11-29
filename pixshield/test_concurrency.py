import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless
from django.db import connection, connections
from django.test import TransactionTestCase, Client
from django.utils import timezone
from .models import Organization, OrganizationQuota, IntegrationKey, SecurityEvent
from .integration import digest

@skipUnless(connection.vendor=="postgresql","Requires PostgreSQL row locks")
class ConcurrentQuotaTests(TransactionTestCase):
    def setUp(self):
        self.org=Organization.objects.create(name="Concurrent")
        self.tokens=["ps_"+c*43 for c in "abcdefgh"]
        for token in self.tokens:
            IntegrationKey.objects.create(organization=self.org,label="Synthetic",digest=digest(token))

    def parallel(self,tokens):
        barrier=Barrier(len(tokens),timeout=15)
        def worker(token):
            try:
                barrier.wait()
                return Client().post("/api/v1/analyze/",json.dumps({"message":"Synthetic"}),content_type="application/json",HTTP_AUTHORIZATION="Bearer "+token).status_code
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=len(tokens)) as pool:
            return list(pool.map(worker,tokens))

    def test_aggregate_boundary(self):
        OrganizationQuota.objects.create(organization=self.org,window_start=timezone.now(),window_count=297)
        statuses=self.parallel(self.tokens)
        self.assertEqual(statuses.count(200),3)
        self.assertEqual(statuses.count(429),5)
        self.assertEqual(OrganizationQuota.objects.get(organization=self.org).window_count,300)
        self.assertEqual(sum(SecurityEvent.objects.filter(organization=self.org,kind="quota.organization").values_list("count",flat=True)),5)

    def test_individual_boundary(self):
        key=IntegrationKey.objects.get(digest=digest(self.tokens[0]))
        key.window_start=timezone.now()
        key.window_count=58
        key.save()
        statuses=self.parallel([self.tokens[0]]*8)
        self.assertEqual(statuses.count(200),2)
        self.assertEqual(statuses.count(429),6)
        key.refresh_from_db()
        self.assertEqual(key.window_count,60)
        self.assertEqual(key.total_requests,2)
        self.assertEqual(sum(SecurityEvent.objects.filter(organization=self.org,kind="quota.credential").values_list("count",flat=True)),6)

    def test_first_window_creation(self):
        self.assertEqual(self.parallel(self.tokens),[200]*8)
        self.assertEqual(OrganizationQuota.objects.get(organization=self.org).window_count,8)

    def test_tenant_independence(self):
        OrganizationQuota.objects.create(organization=self.org,window_start=timezone.now(),window_count=300)
        other=Organization.objects.create(name="Independent")
        token="ps_"+"z"*43
        IntegrationKey.objects.create(organization=other,label="Other",digest=digest(token))
        self.assertEqual(self.parallel([self.tokens[0],token]),[429,200])
        self.assertEqual(OrganizationQuota.objects.get(organization=other).window_count,1)

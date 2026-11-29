from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from .models import LoginThrottle
from .throttle import reserve,LIMIT
class ThrottleTests(TestCase):
    def test_limit(self):
        for _ in range(LIMIT):
            self.assertTrue(reserve("a","127.0.0.1"))
        self.assertFalse(reserve("a","127.0.0.1"))
    def test_expiry(self):
        for _ in range(LIMIT):
            reserve("a","127.0.0.1")
        LoginThrottle.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertTrue(reserve("a","127.0.0.1"))
    def test_separate_account(self):
        for _ in range(LIMIT):
            reserve("a","127.0.0.1")
        self.assertTrue(reserve("b","127.0.0.1"))
    def test_case_normalized(self):
        for _ in range(LIMIT):
            reserve("A","127.0.0.1")
        self.assertFalse(reserve("a","127.0.0.1"))
    def test_endpoint(self):
        for _ in range(LIMIT):
            reserve("a","127.0.0.1")
        response=self.client.post("/api/session/",{"username":"a","password":"wrong"},content_type="application/json")
        self.assertEqual(response.status_code,429)
        self.assertEqual(response["Retry-After"],"600")
    def test_valid_login(self):
        get_user_model().objects.create_user(username="a",password="valid-password")
        self.assertTrue(self.client.post("/api/session/",{"username":"a","password":"valid-password"},content_type="application/json").json()["authenticated"])

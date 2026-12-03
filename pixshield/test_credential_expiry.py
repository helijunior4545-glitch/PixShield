import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from .models import Organization, Membership, IntegrationKey


class CredentialExpiryTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="expiry-owner"
        )
        self.org = Organization.objects.create(
            name="Expiry Test"
        )
        Membership.objects.create(
            organization=self.org,
            user=self.user,
            role="owner"
        )
        self.client.force_login(self.user)
        self.url = (
            f"/api/organizations/{self.org.pk}/credentials/"
        )

    def issue(self, **extra):
        return self.client.post(
            self.url,
            data=json.dumps({
                "label": "Test credential",
                **extra
            }),
            content_type="application/json"
        )

    def analyze(self, token):
        return self.client.post(
            "/api/v1/analyze/",
            data=json.dumps({"message": "Synthetic test"}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}"
        )

    def test_default_expiration(self):
        response = self.issue()
        self.assertEqual(response.status_code, 201)
        key = IntegrationKey.objects.get(
            pk=response.json()["id"]
        )
        remaining = key.expires_at - timezone.now()
        self.assertGreater(
            remaining, timedelta(days=89)
        )
        self.assertLessEqual(
            remaining, timedelta(days=90)
        )

    def test_custom_expiration(self):
        response = self.issue(expires_in_days=30)
        self.assertEqual(response.status_code, 201)
        key = IntegrationKey.objects.get(
            pk=response.json()["id"]
        )
        remaining = key.expires_at - timezone.now()
        self.assertGreater(
            remaining, timedelta(days=29)
        )
        self.assertLessEqual(
            remaining, timedelta(days=30)
        )

    def test_invalid_expiration(self):
        for value in (0, -1, 366, True, "90", None):
            with self.subTest(value=value):
                response = self.issue(
                    expires_in_days=value
                )
                self.assertEqual(
                    response.status_code, 400
                )
        self.assertFalse(
            IntegrationKey.objects.exists()
        )

    def test_expired_key_rejected(self):
        data = self.issue().json()
        IntegrationKey.objects.filter(
            pk=data["id"]
        ).update(
            expires_at=timezone.now()-timedelta(seconds=1)
        )
        response = self.analyze(data["token"])
        self.assertEqual(response.status_code, 401)

    def test_valid_key_accepted(self):
        data = self.issue().json()
        response = self.analyze(data["token"])
        self.assertEqual(response.status_code, 200)

    def test_legacy_key_compatible(self):
        data = self.issue().json()
        IntegrationKey.objects.filter(
            pk=data["id"]
        ).update(expires_at=None)
        response = self.analyze(data["token"])
        self.assertEqual(response.status_code, 200)

    def test_expired_key_does_not_increment_usage(self):
        data = self.issue().json()
        IntegrationKey.objects.filter(
            pk=data["id"]
        ).update(
            expires_at=timezone.now()-timedelta(days=1)
        )
        self.analyze(data["token"])
        key = IntegrationKey.objects.get(pk=data["id"])
        self.assertEqual(key.total_requests, 0)

    def test_expiration_visible_in_listing(self):
        self.issue()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        key = response.json()["keys"][0]
        self.assertIsNotNone(key["expires_at"])
        self.assertNotIn("token", key)
        self.assertNotIn("digest", key)

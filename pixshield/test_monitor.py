from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Organization, Membership, Investigation
from .intelligence import investigate
class MonitorTests(TestCase):
    def setUp(self):
        self.u=get_user_model().objects.create_user(username="monitor")
        self.a=Organization.objects.create(name="A")
        self.b=Organization.objects.create(name="B")
        Membership.objects.create(user=self.u,organization=self.a,role="viewer")
        self.client.force_login(self.u)
        self.url=f"/api/organizations/{self.a.pk}/"
        self.row=Investigation.objects.create(organization=self.a,creator=self.u,evidence=investigate(payload="000201"))
        self.foreign=Investigation.objects.create(organization=self.b,creator=self.u,evidence=investigate(payload="000201"))
    def test_monitor_isolation(self):
        data=self.client.get(self.url+"monitor/").json()
        self.assertEqual(data["investigations_total"],1)
        self.assertEqual([a["id"] for a in data["alerts"]],[str(self.row.pk)])
    def test_foreign_monitor(self):
        self.assertEqual(self.client.get(f"/api/organizations/{self.b.pk}/monitor/").status_code,404)
    def test_guidance(self):
        data=self.client.get(self.url+f"investigations/{self.row.pk}/guidance/").json()
        self.assertEqual(data["mode"],"deterministic")
        self.assertTrue(data["human_review_required"])
    def test_foreign_guidance(self):
        self.assertEqual(self.client.get(self.url+f"investigations/{self.foreign.pk}/guidance/").status_code,404)
    def test_anonymous(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url+"monitor/").status_code,401)

from django.test import SimpleTestCase
from .intelligence import investigate, digest, simulate
class IntelligenceTests(SimpleTestCase):
    def test_digest(self):
        result=investigate(message="urgente")
        self.assertEqual(result["sha256"],digest(result["report"]))
    def test_repeatability(self):
        self.assertEqual(investigate(message="urgente"),investigate(message="urgente"))
    def test_rule_disable(self):
        self.assertEqual(investigate(message="urgente",disabled=["PRESSURE"])["report"]["score"],0)
    def test_unknown_rule(self):
        with self.assertRaises(ValueError):
            investigate(message="urgente",disabled=["unknown"])
    def test_simulation(self):
        self.assertEqual(len(simulate()),3)
    def test_url(self):
        self.assertEqual(investigate(url="http://example.invalid")["report"]["score"],15)
    def test_empty(self):
        with self.assertRaises(ValueError):
            investigate()
    def test_no_raw_message(self):
        self.assertNotIn("urgente",str(investigate(message="urgente")))
    def test_studio(self):
        self.assertContains(self.client.get("/studio/"),"Simulation Lab")
    def test_api(self):
        self.assertEqual(self.client.post("/api/studio/",{"message":"urgente"},content_type="application/json").json()["report"]["score"],20)

from django.test import SimpleTestCase
from .lab import evaluate,FIXTURES
class LabTests(SimpleTestCase):
    def test_counts(self):
        d=evaluate()
        self.assertEqual(sum(d["counts"].values()),len(FIXTURES))
        self.assertGreater(d["counts"]["fn"],0)
    def test_threshold(self):
        self.assertGreaterEqual(evaluate(1)["counts"]["fp"],evaluate(65)["counts"]["fp"])
    def test_disabled(self):
        a=evaluate()
        b=evaluate(disabled=["CREDENTIALS"])
        self.assertTrue(all(x["score"]>=y["score"] for x,y in zip(a["rows"],b["rows"])))
    def test_invalid(self):
        self.assertEqual(self.client.post("/api/lab/",{"threshold":0},content_type="application/json").status_code,400)
    def test_api(self):
        self.assertEqual(self.client.post("/api/lab/",{},content_type="application/json").status_code,200)
    def test_page(self):
        self.assertContains(self.client.get("/lab/"),"Fraud Intelligence Lab")

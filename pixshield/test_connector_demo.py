from django.test import SimpleTestCase
from .connector_demo import simulate

class ConnectorDemoTests(SimpleTestCase):
    def test_connectors(self):
        for kind in ("bank","payment_provider","erp","marketplace"):
            with self.subTest(kind=kind):
                result=simulate(kind)
                self.assertTrue(result["signature_verified"])
                self.assertTrue(result["request_correlated"])
                self.assertTrue(result["tampering_rejected"])
                self.assertFalse(result["persisted"])
                self.assertFalse(result["independently_verified"])
    def test_api(self):
        response=self.client.post("/api/connector-demo/",{"connector":"bank"},content_type="application/json")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["funds_action"],"none")
    def test_invalid(self):
        self.assertEqual(self.client.post("/api/connector-demo/",{"connector":"carrier"},content_type="application/json").status_code,400)
    def test_page(self):
        self.assertContains(self.client.get("/connector-demo/"),"Confiança")
    def test_method(self):
        self.assertEqual(self.client.get("/api/connector-demo/").status_code,405)

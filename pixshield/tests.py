import json
from django.test import SimpleTestCase,Client
from .parser import crc16,sample,inspect,parse,PixFormatError
from .analyzer import analyze

class PixShieldTests(SimpleTestCase):
    def test_crc_reference(self):
        self.assertEqual(crc16(b"123456789"),"29B1")
    def test_synthetic_sample(self):
        self.assertTrue(inspect(sample())["details"]["crc_valid"])
        self.assertEqual(analyze(sample())["status"],"no_structural_warning")
    def test_tamper(self):
        s=sample()
        self.assertEqual(analyze(s[:-4]+"0000")["status"],"high")
    def test_missing_crc(self):
        self.assertEqual(analyze("000201")["status"],"invalid")
    def test_oversize(self):
        self.assertEqual(analyze("A"*2300)["status"],"invalid")
    def test_tlv_utf8_length(self):
        self.assertEqual(parse("5904São".encode()),[("59","São")])
    def test_no_trust_claim(self):
        self.assertIn("fraudulento",analyze(sample())["disclaimer"])
    def test_home(self):
        self.assertContains(self.client.get("/"),"PixShield")
    def test_api(self):
        response=self.client.post("/api/analyze/",data=json.dumps({"payload":sample()}),content_type="application/json")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["score"],0)
    def test_api_bad_payload(self):
        self.assertEqual(self.client.post("/api/analyze/",data="{}",content_type="application/json").status_code,400)
    def test_csrf(self):
        client=Client(enforce_csrf_checks=True)
        response=client.post("/api/analyze/",data=json.dumps({"payload":sample()}),content_type="application/json")
        self.assertEqual(response.status_code,403)

from django.test import SimpleTestCase
from .intelligence import investigate
from .verification import verify
class AdvancedTests(SimpleTestCase):
    def test_account_change(self):
        self.assertIn("ACCOUNT_CHANGE",[x["code"] for x in investigate(message="nova conta")["report"]["findings"]])
    def test_advance_fee(self):
        self.assertIn("ADVANCE_FEE",[x["code"] for x in investigate(message="taxa de liberação")["report"]["findings"]])
    def test_remote_access(self):
        self.assertIn("REMOTE_ACCESS",[x["code"] for x in investigate(message="compartilhe sua tela")["report"]["findings"]])
    def test_punycode(self):
        self.assertIn("PUNYCODE_HOST",[x["code"] for x in investigate(url="https://xn--bcher-kva.invalid")["report"]["findings"]])
    def test_verify(self):
        self.assertTrue(verify(investigate(message="urgente"))["matches"])
    def test_tamper(self):
        e=investigate(message="urgente")
        e["report"]["score"]=0
        self.assertFalse(verify(e)["matches"])
    def test_invalid(self):
        self.assertEqual(self.client.post("/api/verify/",{},content_type="application/json").status_code,400)
    def test_api(self):
        self.assertTrue(self.client.post("/api/verify/",investigate(message="urgente"),content_type="application/json").json()["matches"])
    def test_page(self):
        self.assertContains(self.client.get("/verify/"),"Verificação de evidências")

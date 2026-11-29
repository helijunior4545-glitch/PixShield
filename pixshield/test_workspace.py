from django.test import SimpleTestCase
class WorkspaceTests(SimpleTestCase):
    def test_workspace(self):
        r=self.client.get("/workspace/")
        self.assertContains(r,"Central de operações")
        self.assertEqual(r["Cache-Control"],"no-store")
        self.assertIn("frame-ancestors 'none'",r["Content-Security-Policy"])
    def test_csrf_cookie(self):
        self.assertIn("csrftoken",self.client.get("/workspace/").cookies)

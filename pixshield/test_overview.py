from django.test import SimpleTestCase
class OverviewTests(SimpleTestCase):
    def test_overview(self):
        self.assertContains(self.client.get("/overview/"),"Antes de pagar")
    def test_navigation(self):
        for path in ("/","/workspace/","/lab/"):
            self.assertContains(self.client.get(path),"/overview/")

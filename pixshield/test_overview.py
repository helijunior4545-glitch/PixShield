from django.test import SimpleTestCase
class OverviewTests(SimpleTestCase):
    def test_overview(self):
        response=self.client.get("/overview/")
        self.assertContains(response,"De dias para horas.")
        self.assertContains(response,'href="/acceleration/"')
        self.assertContains(response,'href="/hub/"')
        self.assertContains(response,"Meta experimental")
    def test_navigation(self):
        for path in ("/","/workspace/","/lab/"):
            self.assertContains(self.client.get(path),"/overview/")

    def test_public_demo_journey(self):
        for path in ("/hub/","/acceleration/","/connector-demo/"):
            self.assertEqual(self.client.get(path).status_code,200)
        self.assertContains(self.client.get("/acceleration/"),'href="/connector-demo/"')
        self.assertEqual(self.client.get("/api/acceleration/benchmark/").json()["parallel_hours"],14)

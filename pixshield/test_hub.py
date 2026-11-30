from django.test import SimpleTestCase

class HubTests(SimpleTestCase):
    def test_hub(self):
        response=self.client.get("/hub/")
        self.assertContains(response,"Central de inteligência")
        self.assertContains(response,'href="/dispute-workspace/"')
    def test_landing_link(self):
        self.assertContains(self.client.get("/overview/"),'href="/hub/"')
    def test_read_only(self):
        self.assertEqual(self.client.post("/hub/").status_code,405)

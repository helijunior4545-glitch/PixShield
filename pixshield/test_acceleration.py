from django.test import SimpleTestCase
from .acceleration import readiness

class AccelerationTests(SimpleTestCase):
    def test_parallel(self):
        r=readiness({"a":{"status":"pending","depends_on":[]},"b":{"status":"pending","depends_on":[]},"c":{"status":"pending","depends_on":["a","b"]}})
        self.assertEqual(r["ready"],["a","b"])
        self.assertEqual(r["blocked"],["c"])
    def test_completed(self):
        r=readiness({"a":{"status":"completed","depends_on":[]},"b":{"status":"pending","depends_on":["a"]}})
        self.assertEqual(r["ready"],["b"])
        self.assertEqual(r["completed"],1)
        self.assertEqual(r["conclusion"],"inconclusive")
    def test_empty(self):
        self.assertTrue(readiness({})["human_review_required"])
    def test_page(self):
        self.assertContains(self.client.get("/acceleration/"),"24 h")

    def test_benchmark(self):
        from .acceleration import benchmark
        r=benchmark()
        self.assertEqual(r["serial_hours"],28)
        self.assertEqual(r["parallel_hours"],14)
        self.assertEqual(r["reduction_percent"],50)
        self.assertFalse(r["measured"])
    def test_benchmark_api(self):
        self.assertEqual(self.client.get("/api/acceleration/benchmark/").json()["synthetic"],True)

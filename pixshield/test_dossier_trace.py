from django.test import SimpleTestCase
from .dossier_trace import trace,extend_plan

class DossierTraceTests(SimpleTestCase):
    def engine(self,signals):
        return {"source":{"schema":"test.v1","review_signals":signals}}
    def test_stable_identity(self):
        m={"evidence":[{"id":"a"},{"id":"b"}],"declarations":[]}
        a=trace(self.engine([{"code":"x","evidence_ids":["a","b"]}]),m)
        b=trace(self.engine([{"code":"x","evidence_ids":["b","a"]}]),m)
        self.assertEqual(a[0]["id"],b[0]["id"])
    def test_unresolved(self):
        r=trace(self.engine([{"code":"x","evidence_id":"missing"}]),{"evidence":[],"declarations":[]})
        self.assertEqual(r[0]["references"][0]["resolution"],"unresolved")
    def test_external_reference(self):
        r=trace(self.engine([{"evidence_id":"a","matches":[{"evidence_id":"b","transaction_id":"t"}]}]),{"evidence":[{"id":"a"}],"declarations":[]})
        self.assertEqual(r[0]["references"][1]["resolution"],"engine_reference_only")
    def test_plan_dependency(self):
        base={"tasks":[{"id":"human_review","depends_on":[]}],"truncated":False}
        signals=trace(self.engine([{"code":"x","evidence_id":"a"}]),{"evidence":[],"declarations":[]})
        p=extend_plan(base,signals,True)
        self.assertEqual(p["parallel_waves"][0],["expand_scope"])
        self.assertEqual(p["parallel_waves"][-1],["human_review"])
        self.assertEqual(p["tasks"][1]["signal_id"],signals[0]["id"])
    def test_declaration_reference(self):
        r=trace(self.engine([{"code":"x","declaration_ids":["d"]}]),{"evidence":[],"declarations":[{"id":"d"}]})
        self.assertEqual(r[0]["references"][0]["resolution"],"local_manifest")

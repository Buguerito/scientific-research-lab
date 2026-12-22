import tempfile
import unittest
from pathlib import Path
from examples.cycle import demo, fixture, verify_fixture
from lab.workflow import state, submit, start, render
from lab.store import save


class CycleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name) / "case"

    def advance(self, stage, mode="quick", proof=False):
        start(self.d, "Pregunta", mode, "physics")
        s = state(self.d)
        while s["stage"] != stage:
            verify_fixture(self.d,s,[])
            item = fixture(s, [])
            if proof and s["stage"] == "derivation":
                item["claims"] = [dict(kind="demostrado", statement="1=1",
                                      proof="Por reflexividad.", complete=True, gaps=[])]
            s = submit(self.d, item)
        return s

    def test_roundtrip(self):
        manuscript = Path(demo(self.d))
        self.assertIn("Numérico", manuscript.read_text(encoding="utf-8"))
        with self.assertRaises(FileExistsError):
            render(self.d)

    def test_budget(self):
        s = self.advance("literature")
        self.assertEqual(submit(self.d, dict(fixture(s, []), tokens=s["remaining"]))["stage"], "escalate")

    def test_independent(self):
        s = self.advance("review")
        for delta in [dict(roles=["principal_investigator"]), dict(target="old"), dict(objections=["gap"])]:
            with self.assertRaises(ValueError):
                submit(self.d, dict(fixture(s, []), **delta))
        self.assertEqual(submit(self.d, dict(fixture(s, []), verdict="revise"))["stage"], "escalate")

    def test_revise(self):
        s = self.advance("review", "deep")
        new = submit(self.d, dict(fixture(s, []), verdict="revise"))
        self.assertEqual(new["iteration"], 2)
        self.assertIsNotNone(new["records"]["previous_review"])
        self.assertLess(new["remaining"], s["remaining"])

    def test_frontier(self):
        s = self.advance("methods", "frontier")
        self.assertEqual(len(s["roles"]), 3)
        item = fixture(s, [])
        item["methods"][0]["approach"] = item["methods"][1]["approach"]
        with self.assertRaises(ValueError):
            submit(self.d, item)

    def test_seal(self):
        self.advance("methods")
        f = self.d / "v1/hypotheses.json"
        f.write_text(f.read_text(encoding="utf-8").replace("1e-12", "1e-8"), encoding="utf-8")
        with self.assertRaises(ValueError):
            state(self.d)

    def test_human_gate(self):
        s = self.advance("publication", proof=True)
        with self.assertRaises(FileNotFoundError):
            submit(self.d, fixture(s, []))
        save(self.d / "v1/human.json", dict(parent="stale", reviewer="fixture",
                                            proof_and_translation_checked=True))
        with self.assertRaises(ValueError):
            submit(self.d, fixture(s, []))

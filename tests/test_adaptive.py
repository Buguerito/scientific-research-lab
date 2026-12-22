import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from examples.cycle import fixture, verify_fixture
from lab.adaptive import memory, recommend, route, recall
from lab.workflow import start, state, submit


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name) / "x"
        start(self.d, "Q", "deep", "physics")

    def advance(self, stage):
        s = state(self.d)
        while s["stage"] != stage:
            verify_fixture(self.d,s,[])
            s = submit(self.d, fixture(s, []))
        return s

    def test_route(self):
        s = self.advance("methods")
        self.assertEqual(recommend(self.d, s)["batch"], 2)
        for role in s["roles"]:
            self.assertEqual(list(route(self.d, s, role)["context"]), ["hypotheses"])
        with self.assertRaises(ValueError):
            route(self.d, s, "adversarial_reviewer")

    def test_dependencies(self):
        s = self.advance("experiment")
        item = fixture(s, [])
        item["claims"][0]["depends_on"] = ["missing"]
        with self.assertRaises(ValueError):
            submit(self.d, item)

    def test_metrics(self):
        s = self.advance("done")
        metrics = memory(self.d, s)["metrics"]
        self.assertIsNone(metrics["tokens_per_accepted"])
        self.assertEqual(metrics["accepted_claims"], 1)
        self.assertIsNone(metrics["agents"])
        ref = "v1/experiment.json#/claims/0"
        self.assertIn("evidence", recall(self.d, s, ref)["claim"])
        with self.assertRaises(ValueError):
            recall(self.d, s, "../problem.json")

    def test_failed(self):
        s = self.advance("review")
        with self.assertRaises(ValueError):
            submit(self.d, dict(fixture(s, []), tests=dict(passed=[], failed=["x"], skipped=[])))

    def test_blind(self):
        s = self.advance("review")
        submit(self.d, dict(fixture(s, []), verdict="revise", objections=["secret"]))
        s = self.advance("review")
        self.assertNotIn("secret", str(route(self.d, s, s["roles"][0])))

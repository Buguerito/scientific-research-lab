import json
import unittest
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory

from examples.cycle import fixture
from lab.adaptive import recommend, route
from lab.store import read, save
from lab.verification import run
from lab.verification.numerical import compare
from lab.workflow import effective, gate, start, state, submit


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.enterContext(chdir(self.enterContext(TemporaryDirectory())))
        self.folder = Path("research/gate")

    def prepare(self, kind="numérico", extra=None, **options):
        start(self.folder, "Error", "quick", "physics", overrides=options)
        s = state(self.folder)
        while s["stage"] != "review":
            item = fixture(s, [])
            if s["stage"] == "experiment":
                item["claims"][0].update(kind=kind, votes=["SECRET"])
                if extra:
                    item["claims"][0]["verification_requirements"] = extra
                    item["claims"].append(dict(kind="abierto",statement="Q",evidence="pending"))
                item["private"] = "SECRET"
            s = submit(self.folder, item)
        return s

    def check_value(self, value, change=None):
        return run("gate", compare, claim_id="v1/experiment.json#/claims/0",
                   domain="R", assumptions="finite", actual=value, reference=1.,
                   atol=0., rtol=0., change=change)

    def test_legacy(self):
        save(self.folder/"problem.json", dict(mode="quick", domain="physics", question="Q"))
        cfg = effective(state(self.folder))
        self.assertEqual(cfg["criteria"], [])
        self.assertEqual(cfg["assumptions"], [])
        self.assertNotIn("contract", read(self.folder/"problem.json"))

    def test_missing_and_stale(self):
        s = self.prepare(token_limit=50000)
        self.assertEqual(effective(s)["review_budget"], 10000)
        self.assertEqual(recommend(self.folder,s)["level"], "L0")
        with self.assertRaises(ValueError):
            route(self.folder,s,s["roles"][0])
        with self.assertRaises(ValueError):
            submit(self.folder,fixture(s,[]))
        self.check_value(1.)
        with self.assertRaises(ValueError):
            submit(self.folder,fixture(s,[]))
        current = state(self.folder)
        packet = route(self.folder,current,current["roles"][0])
        self.assertTrue(packet["fresh_thread"])
        self.assertNotIn("SECRET",json.dumps(packet))
        with self.assertRaises(ValueError):
            submit(self.folder,dict(fixture(current,[]),critical_issues=["units"]))
        accepted = submit(self.folder,fixture(current,[]))
        self.assertNotIn("reports",accepted["records"]["review"]["gate"])
        self.check_value(2.,"different input")
        with self.assertRaises(ValueError):
            submit(self.folder,fixture(accepted,[]))

    def test_recovery(self):
        self.prepare()
        first = self.check_value(0.)
        with self.assertRaisesRegex(ValueError,"idéntico"):
            self.check_value(0.,"repeat")
        with self.assertRaisesRegex(ValueError,"diagnóstico"):
            self.check_value(1.)
        second = self.check_value(1.,"corrected input units")
        self.assertEqual(read(Path(second["evidence"]))["previous"],first["verification_id"])
        result = gate(self.folder,state(self.folder))
        self.assertFalse(result["feedback"])
        self.assertEqual([x["status"] for x in result["reports"]],["FAILED","PASSED"])
        with self.assertRaisesRegex(ValueError,"agotados"):
            self.check_value(2.,"different input")

    def test_exhaustion(self):
        self.prepare(max_attempts=1)
        path = Path(self.check_value(0.)["evidence"])
        self.assertEqual(read(path)["decision"],"BLOCKED")
        self.assertEqual(recommend(self.folder,state(self.folder))["level"],"L4")
        path.write_text(path.read_text(encoding="utf8")+" ",encoding="utf8")
        with self.assertRaisesRegex(ValueError,"alterada"):
            state(self.folder)

    def test_open(self):
        self.prepare("abierto")
        def uncertain():
            raise ArithmeticError("precision")
        run("gate",uncertain,kind="REGRESSION_TEST",claim_id="v1/experiment.json#/claims/0",
            domain="R",assumptions="finite")
        s = state(self.folder)
        result = submit(self.folder,fixture(s,[]))
        self.assertEqual(result["records"]["review"]["gate"]["outcome"],"INCONCLUSIVE")

    def test_explicit_requirement(self):
        self.prepare(verification_requirements=["FORMAL_PROOF"])
        self.check_value(1.)
        self.assertEqual(recommend(self.folder,state(self.folder))["level"],"L3")

    def test_local_requirement(self):
        self.prepare(extra=["PROPERTY_BASED_TEST"])
        self.check_value(1.)
        feedback = gate(self.folder,state(self.folder))["feedback"]
        self.assertEqual(len(feedback),1)
        self.assertTrue(feedback[0]["claim"].endswith("/0"))
        self.assertIn("PROPERTY_BASED_TEST",feedback[0]["reason"])

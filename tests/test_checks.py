import json
import tempfile
import unittest
import tomllib
from pathlib import Path
from lab import formal, library
from lab.evaluation import evaluate, usage
from lab.store import read, save
from lab.workflow import DOMAINS, plan


class Checks(unittest.TestCase):
    def test_roles(self):
        roles = set()
        for domain in DOMAINS:
            for values in plan(dict(domain=domain, mode="frontier")).values():
                roles.update(values)
        self.assertEqual(len(roles), 10)
        for role in roles:
            spec = tomllib.loads(Path(f".codex/agents/{role}.toml").read_text(encoding="utf-8"))
            self.assertEqual(spec["name"], role)
            self.assertTrue(spec["developer_instructions"])
        cfg = tomllib.loads(Path(".codex/config.toml").read_text())
        self.assertEqual(cfg["agents"]["max_concurrent_threads_per_session"], 3)

    def test_catalog(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "db"
            self.assertEqual([len(library.search(str(i), 20, db)) for i in (382, 383, 384)], [8, 3, 1])
            self.assertIn(library.REV, library.search("Schanuel", db=db)[0]["url"])

    def test_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "log"
            f.write_text((json.dumps(dict(type="turn.completed", usage=dict(input_tokens=20, output_tokens=8,
                         cached_input_tokens=12, reasoning_output_tokens=4))) + "\n")*2)
            self.assertEqual(usage(f)["tokens"], 56)

    def test_network_down(self):
        def unavailable(_):
            raise TimeoutError()
        self.assertEqual(library.verify({"doi":"10.0000/abc"}, unavailable), "unknown")

    def test_evaluation(self):
        self.assertTrue(evaluate()["passed"])

    def test_fake_proofs(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            save(d/"statement.json", read(Path("formal/parity/statement.json")))
            for code in ("sorry", "admit", "by\n  axiom fake : False"):
                (d/"Result.lean").write_text("theorem labResult : False := " + code)
                with self.assertRaisesRegex(ValueError, "prohibida"):
                    formal.check(d)
        for output in ["", "'labResult' depends on axioms: [propext, external]"]:
            with self.assertRaises(ValueError):
                formal.axioms(output)

    @unittest.skipUnless(formal.executable("lean"), "Lean no instalado")
    def test_wrong_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            save(d/"statement.json", read(Path("formal/parity/statement.json")))
            (d/"Result.lean").write_text("theorem labResult : True := by trivial")
            with self.assertRaisesRegex(ValueError, "mismatch|expected"):
                formal.check(d)

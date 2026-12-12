import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from lab.store import project, save, read, validate


class StoreTests(unittest.TestCase):
    def test_preserve(self):
        with TemporaryDirectory() as tmp:
            p = project("onda", Path(tmp)) / "problem.json"
            save(p, {"question": "¿Existe?"})
            with self.assertRaises(FileExistsError):
                save(p, {})
            self.assertEqual(read(p)["question"], "¿Existe?")

    def test_reject(self):
        for bad in ["..", "a/b", "D:abc"]:
            with self.assertRaises(ValueError):
                project(bad)
        with self.assertRaises(ValueError):
            validate({"kind": "demostrado", "statement": "P", "complete": True,
                      "proof": "Falta un lema", "gaps": ["lema"]})
        with self.assertRaises(ValueError):
            validate({"kind": "numérico", "statement": "x=1"})

from contextlib import chdir, closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from examples.cycle import fixture, verify_fixture
from lab.adaptive import memory, recall
from lab.evidence import graph
from lab.store import read,save
from lab.verification import run
from lab.verification.numerical import compare
from lab.workflow import start,state,submit

CLAIM="v1/derivation.json#/claims/0"
RESULT="v1/experiment.json#/claims/0"
DB=Path(".lab/graphs/toy/evidence.sqlite")
NOTE=dict(entities=[dict(id="regular",type="assumption",body="Regularidad $u \\in C^2$"),
                    dict(id="test",type="counterexample",body="Caso candidato")],
          relationships=[[CLAIM,"ASSUMES","note/regular"],[CLAIM,"DEPENDS_ON","v1/hypotheses.json"],
                         ["note/test","RELATED_TO",CLAIM],[CLAIM,"CITES","v1/literature.json#/references/0"]])


class GraphTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        self.d=Path("research/toy")
        start(self.d,"Test","quick","physics")

    def advance(self,kind="conjetura",stage="done"):
        s=state(self.d)
        while s["stage"]!=stage:
            verify_fixture(self.d,s,[])
            if s["stage"]=="counterexamples" and kind=="numérico":
                self.check_run(1)
            item=fixture(s,[])
            if s["stage"]=="derivation":
                item["claims"]=[dict(statement="x=x",kind=kind,evidence="Falta argumento",
                                     proof="Reflexividad" if kind=="demostrado" else "",
                                     complete=True,gaps=[])]
            if s["stage"]=="experiment":
                item["claims"][0]["depends_on"]=[CLAIM]
            s=submit(self.d,item)
        return s

    def check_run(self,x):
        return run("toy",compare,claim_id=CLAIM,assumptions="x real",domain="R",
                   actual=x,reference=1,atol=0,rtol=0,change="contrastar otro valor" if x!=1 else None)

    def test_roundtrip(self):
        self.advance()
        first=graph("toy","add",NOTE)
        self.assertEqual(first,graph("toy","add",NOTE))
        self.assertEqual(graph("toy","search","regularidad")[0]["id"],"note/regular")
        self.assertIn(RESULT,{x["id"] for x in graph("toy","impact","note/regular")})
        self.assertNotIn("note/test",{x["id"] for x in graph("toy","impact","note/regular")})
        exported=graph("toy","export")
        self.assertIn("C^2",(Path(exported["path"])/"graph.md").read_text(encoding="utf8"))
        DB.rename(DB.with_suffix(".backup"))
        self.assertEqual(exported,graph("toy","export"))
        with closing(sqlite3.connect(DB)) as db:
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(),[])
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],1)

    def test_no_promotion(self):
        self.advance()
        a=self.check_run(1)
        with self.assertRaises(ValueError):
            self.check_run(1)
        run("toy",compare,assumptions="x real",domain="R",actual=1,reference=1,atol=0,rtol=0)
        meta=graph("toy","show",CLAIM)["metadata"]
        self.assertEqual(meta["status"],"CONJECTURE")
        self.assertEqual(meta["controls"],["PASSED"])
        self.assertFalse(meta["accepted"])
        self.assertEqual(len(graph("toy","equivalent","run/"+a["verification_id"])),2)
        self.assertFalse((self.d/"v1/human.json").exists())
        Path(a["evidence"]).write_text("{}")
        with self.assertRaises(ValueError):
            graph("toy")

    def test_negative(self):
        s=self.advance("numérico")
        self.assertTrue(recall(self.d,s,RESULT))
        self.check_run(2)
        self.assertFalse(memory(self.d,s)["results"][RESULT]["reusable"])
        with self.assertRaises(ValueError):
            recall(self.d,s,RESULT)
        self.assertTrue(graph("toy","show",RESULT)["metadata"]["review_required"])

    def test_human(self):
        self.advance("demostrado","publication")
        self.assertEqual(graph("toy","show",CLAIM)["metadata"]["status"],"DERIVED")
        self.assertFalse((self.d/"v1/human.json").exists())
        with self.assertRaises(FileNotFoundError):
            submit(self.d,fixture(state(self.d),[]))

    def test_transaction(self):
        self.advance()
        before=graph("toy")
        for data in (dict(relationships=[[CLAIM,"ASSUMES","missing"]]),
                     dict(relationships=[[CLAIM,"DEPENDS_ON",RESULT]]),
                     dict(relationships=[[RESULT,"VERIFIED_BY",CLAIM]]),
                     dict(entities=[dict(type="claim",id="fake",body="x",kind="demostrado")])):
            with self.assertRaises(ValueError):
                graph("toy","add",data)
        self.assertEqual(before,graph("toy"))
        self.assertEqual(list((self.d/"graph").glob("*.json")),[])

    def test_supersession(self):
        self.advance("numérico")
        graph("toy","add",NOTE)
        graph("toy","add",dict(entities=[dict(type="assumption",id="new",body="C3")],
                              relationships=[["note/new","SUPERSEDES","note/regular"]]))
        self.assertIn(RESULT,{x["id"] for x in graph("toy","pending")})
        self.assertTrue(graph("toy","show","note/regular")["metadata"]["review_required"])

    def test_future_schema(self):
        graph("toy")
        with closing(sqlite3.connect(DB)) as db:
            db.execute("PRAGMA user_version=99")
        with self.assertRaises(ValueError):
            graph("toy")

    def test_parallel_reads(self):
        from concurrent.futures import ThreadPoolExecutor
        self.advance()
        expected=graph("toy")
        with ThreadPoolExecutor(3) as pool:
            answers=list(pool.map(graph,["toy"]*4))
        self.assertEqual(answers,[expected]*4)

    def test_unbound_and_unknown(self):
        self.advance()
        with self.assertRaises(ValueError):
            run("toy",compare,claim_id="missing",assumptions="finite",domain="R",
                actual=1,reference=1,atol=0,rtol=0)
        report=run("toy",compare,assumptions="finite",domain="R",
                   actual=1,reference=1,atol=0,rtol=0)
        self.assertFalse(graph("toy","show","run/"+report["verification_id"])["metadata"]["bound"])
        self.assertEqual(graph("toy","show",CLAIM)["metadata"]["controls"],[])

    def test_history_and_paging(self):
        self.advance()
        data=dict(entities=[dict(id=f"n{i}",type="note",body=f"serie {i}") for i in range(7)])
        graph("toy","add",data)
        self.assertEqual(len(graph("toy","search","serie")),5)
        self.assertGreaterEqual(len(graph("toy","search","serie",5)),2)
        self.assertEqual(graph("toy","show",CLAIM)["metadata"]["kind"],"conjetura")
        path=next((self.d/"graph").glob("*.json"))
        path.write_text("{}")
        with self.assertRaises(ValueError):
            graph("toy","pending")

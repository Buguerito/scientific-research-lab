"""Benchmark F. Synthetic workflow only, never uses an existing research folder."""
from contextlib import chdir
from pathlib import Path
import sys

from examples.cycle import fixture
from lab.evidence import graph
from lab.store import require,save
from lab.verification import run
from lab.verification.numerical import compare
from lab.workflow import start,state,submit


def benchmark(root):
    root.mkdir(parents=True,exist_ok=False)
    with chdir(root):
        folder=Path("research/demo")
        start(folder,"¿Se conserva la norma al multiplicar por i?","quick","math")
        s=state(folder)
        claim="v1/derivation.json#/claims/0"
        observed="v1/experiment.json#/claims/0"
        while s["stage"]!="counterexamples":
            item=fixture(s,[])
            item.update({
                "literature":dict(summary="Caso sintético autocontenido",references=[],
                                  limitations="Sin fuentes externas"),
                "hypotheses":dict(summary="Isometría",hypothesis="|i z| = |z|",
                                  falsifier="Un z finito con diferencia exacta no nula"),
                "methods":dict(summary="Comparar dos vías",methods=[
                    dict(role=role,approach=approach,prediction="Norma invariante")
                    for role,approach in zip(s["roles"],["Producto conjugado","Evaluación puntual"])]),
                "derivation":dict(summary="Para z=a+ib, iz=-b+ia. Comparar las normas al cuadrado.",
                                  claims=[dict(kind="conjetura",statement="|i z| = |z|",
                                               evidence="Argumento pendiente de revisión")]),
                "experiment":dict(summary="Evaluar en z=3+4i",command="python -m examples.evidence_graph DEST",
                                  claims=[dict(kind="numérico",statement="|3+4i|=|-4+3i|=5",
                                               evidence="Cálculo puntual con complex de Python",
                                               depends_on=[claim])])
            }[s["stage"]])
            s=submit(folder,item)
        note=dict(entities=[dict(id="finite",type="assumption",body="Componentes reales finitas"),
                            dict(id="overflow",type="counterexample",
                                 body="Posible desbordamiento al elevar al cuadrado. Revisar el algoritmo.")],
                  relationships=[[claim,"DEPENDS_ON","v1/hypotheses.json"],
                                 [claim,"ASSUMES","note/finite"],
                                 ["note/overflow","RELATED_TO",claim]])
        graph("demo","add",note)
        z=3+4j
        receipt=run("demo",compare,claim_id=claim,domain="z=3+4i",assumptions="Aritmética finita",
                    actual=abs(1j*z),reference=abs(z),atol=0,rtol=0)
        meta=graph("demo","show",claim)["metadata"]
        impacts=graph("demo","impact","note/finite")
        require(meta["kind"]=="conjetura" and meta["status"]=="CONJECTURE"
                and meta["controls"]==["PASSED"] and meta["pending"]
                and {x["id"] for x in impacts}=={claim,observed},"falló control F")
        report=dict(receipt=receipt,claim=meta,impact=impacts,export=graph("demo","export"),
                    counts=graph("demo"),passed=True)
        save(Path("result.json"),report)
        return report["counts"]


if __name__=="__main__":
    print(benchmark(Path(sys.argv[1])))

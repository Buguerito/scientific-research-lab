"""Controles de regresión con verdad conocida. No mide inteligencia de un modelo."""
import json
import time
from pathlib import Path
from urllib.error import HTTPError

import sympy as sp

from .examples import run
from .formal import axioms, check, executable
from .library import verify
from .store import read, require, validate


def usage(path):
    rows = []
    with path.open(encoding="utf-8-sig") as f:
        for line in f:
            e = json.loads(line)
            if e.get("type") == "turn.completed":
                rows.append(e["usage"])
    require(rows, "sin eventos turn.completed")
    require(all(type(u.get(k, 0)) is int and u.get(k, 0) >= 0 for u in rows
                for k in ("input_tokens", "output_tokens", "cached_input_tokens"))
            and all(u.get("cached_input_tokens", 0) <= u["input_tokens"] for u in rows),
            "telemetría inválida")
    total = sum(u["input_tokens"] + u["output_tokens"] for u in rows)
    cache = sum(u.get("cached_input_tokens", 0) for u in rows)
    require(total >= cache >= 0 and total > 0, "telemetría inválida")
    return dict(tokens=total, cached_input=cache, turns=len(rows),
                input_tokens=sum(u["input_tokens"] for u in rows),
                output_tokens=sum(u["output_tokens"] for u in rows))


def bibliography():
    refs = read(Path("library/references.json"))
    records = {"10.1038/323533a0": ("Learning representations by back-propagating errors", "Rumelhart", 1986),
               "10.1086/260062": ("The Pricing of Options and Corporate Liabilities", "Black", 1973),
               "10.1090/s0025-5718-1965-0178586-1":
                   ("An algorithm for the machine calculation of complex Fourier series", "Cooley", 1965)}
    def fixture(url):
        doi = url.split("works/")[1]
        if doi not in records:
            raise HTTPError(url, 404, "missing", {}, None)
        title, author, year = records[doi]
        return json.dumps({"message": {"title": [title], "DOI": doi, "author": [{"family": author}],
                                       "published": {"date-parts": [[year]]}}})
    a = refs[0]
    cases = [(r, "match") for r in refs] + [
        (dict(a, title="A fabricated theorem"), "mismatch"), (dict(a, year=1900), "mismatch"),
        (dict(a, author="Inventado"), "mismatch"), (dict(a, doi="10.9999/lab.fake"), "not_found"),
        (dict(a, doi="xxx"), "invalid")]
    return [verify(ref, fixture) == expected for ref, expected in cases]


def rejected(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def score(items):
    return dict(passed=sum(items), total=len(items), fraction=sum(items)/len(items))


def evaluate():
    start = time.perf_counter()
    runs = [run(name) for name in ("math", "physics", "finance", "ai")]
    repeat = [r["sha256"] == run(r["case"])["sha256"] for r in runs]
    x = sp.Symbol("x")
    math = [runs[0]["result"]["passed"], sp.diff(sp.integrate(x**3, x), x) == x**3,
            sp.limit(sp.sin(x)/x, x, 0) == 1, sp.det(sp.Matrix([[2, 1], [1, 2]])) == 3]
    errors = [runs[0]["result"]["counterexample"] == 2,
              rejected(lambda: validate({"statement": "P", "kind": "demostrado",
                                         "complete": False, "proof": "P", "gaps": ["lema"]})),
              rejected(lambda: axioms("'labResult' depends on axioms: [sorryAx]")),
              rejected(lambda: axioms("'labResult' depends on axioms: [Classical.choice, Fake]")),
              abs(runs[2]["result"]["analytic"] - 11.0) > 1e-8]
    bib = bibliography()
    report = check(Path("formal/parity")) if executable("lean") else None
    verified = [r["result"]["passed"] and ok for r, ok in zip(runs, repeat)]
    return dict(math_accuracy=score(math), reproducibility=score(repeat), bibliography=score(bib),
                error_detection=score(errors), verified_controls=score(verified), lean=report,
                llm_tokens=0, elapsed_seconds=time.perf_counter()-start, runs=runs,
                passed=all(math + repeat + bib + errors + verified))

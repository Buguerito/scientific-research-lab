"""Punto de entrada para el coordinador y para ejecuciones manuales."""
import argparse
import json
import sqlite3
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

from . import formal, library, workflow as wf
from .store import project, read, save


def arguments():
    parser = argparse.ArgumentParser(prog="python -m lab")
    commands = parser.add_subparsers(required=True, dest="cmd")
    graph = commands.add_parser("graph")
    graph.add_argument("id")
    graph.add_argument("action",choices=("sync","add","show","links","impact","pending",
                                         "search","equivalent","export"))
    graph.add_argument("value",nargs="?")
    graph.add_argument("--offset",type=int,default=0)
    from .compact import OPS
    compact = commands.add_parser("compact")
    compact.add_argument("operation", choices=OPS)
    compact.add_argument("path", nargs="?")
    compact.add_argument("query", nargs="?")
    compact.add_argument("--native", action="store_true")
    new = commands.add_parser("new")
    new.add_argument("id")
    new.add_argument("domain", choices=wf.DOMAINS)
    new.add_argument("question")
    new.add_argument("--mode", choices=wf.MODES, default="quick")
    new.add_argument("--parent")
    new.add_argument("--contract", type=Path, help="ajustes opcionales del contrato")
    for name in ["submit", "status", "publish", "route", "memory"]:
        p = commands.add_parser(name)
        p.add_argument("id")
        if name == "route":
            p.add_argument("role")
        if name == "memory":
            p.add_argument("--claim")
        if name == "submit":
            p.add_argument("file", type=Path)
            p.add_argument("--events", type=Path)
    for name in ["lean", "verify", "usage", "snapshot"]:
        p = commands.add_parser(name)
        p.add_argument("path", type=Path)
        if name == "snapshot":
            p.add_argument("--out", type=Path, required=True)
    commands.add_parser("search").add_argument("query")
    p = commands.add_parser("lookup")
    p.add_argument("source", choices=["arxiv", "openalex", "crossref"])
    p.add_argument("query")
    p = commands.add_parser("example")
    p.add_argument("case", choices=["math", "physics", "finance", "ai", "torch"])
    p.add_argument("--seed", default=42, type=int)
    p.add_argument("--out", type=Path)
    commands.add_parser("evaluate").add_argument("--out", type=Path)
    commands.add_parser("doctor")
    return parser.parse_args()


def dispatch(a):
    if a.cmd == "graph":
        from .evidence import graph
        if a.action=="add" and not a.value:
            raise ValueError("indica un JSON de anotaciones")
        return graph(a.id,a.action,read(Path(a.value)) if a.action=="add" else a.value,a.offset)
    if a.cmd == "compact":
        from .compact import execute
        result = execute(a.operation, a.path, a.query, a.native)
        return {k: result[k] for k in ("backend", "original", "exit_code", "passed", "view")
                if k in result}
    if a.cmd == "doctor":
        return {"python": sys.version.split()[0],
                "packages": {p: bool(find_spec(p)) for p in ("numpy", "sympy", "mpmath", "scipy", "torch")},
                "tools": {p: bool(formal.executable(p)) for p in
                          ("lean", "lake", "wolframscript", "git", "gh", "codex", "pdflatex", "bibtex")},
                "mathlib_checkout": Path("formal/.lake/packages/mathlib/Mathlib.lean").exists()}
    if a.cmd in ("new", "status", "submit", "publish", "route", "memory"):
        from .adaptive import memory, recall, recommend, route
        d = project(a.id)
        if a.cmd == "new":
            parent = None
            if a.parent:
                parent = dict(id=a.parent, sha256=wf.state(project(a.parent))["parent"])
            wf.start(d, a.question, a.mode, a.domain, parent,
                     read(a.contract) if a.contract else None)
        if a.cmd == "submit":
            item = read(a.file)
            if a.events:
                from .evaluation import usage
                stats = usage(a.events)
                item.update(usage="measured", tokens=stats["tokens"])
                item.setdefault("metrics", {}).update({k: stats[k] for k in
                                                       ("input_tokens", "output_tokens")})
            wf.submit(d, item)
        if a.cmd == "publish":
            return wf.render(d)
        result = wf.state(d)
        if a.cmd == "route":
            return route(d, result, a.role)
        if a.cmd == "memory":
            if a.claim:
                return recall(d, result, a.claim)
            return memory(d, result)
        result["planner"] = recommend(d, result)
        result.pop("records")
        return result
    if a.cmd == "search":
        return library.search(a.query)
    if a.cmd == "lookup":
        return library.lookup(a.source, a.query)
    if a.cmd == "snapshot":
        library.snapshot(a.path, a.out)
        return str(a.out)
    if a.cmd == "verify":
        return [dict(ref, status=library.verify(ref)) for ref in read(a.path)]
    if a.cmd == "lean":
        return formal.check(a.path)
    if a.cmd == "example":
        from .examples import run
        result = run(a.case, a.seed)
    elif a.cmd == "evaluate":
        from .evaluation import evaluate
        result = evaluate()
    else:
        from .evaluation import usage
        return usage(a.path)
    if a.out:
        save(a.out, result)
    return result


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = dispatch(arguments())
        if isinstance(result, dict) and "backend" in result and "original" in result and "view" in result:
            print(result["backend"], result["original"], result.get("exit_code", ""))
            print(result["view"])
            return result.get("exit_code", 0)
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        if isinstance(result, dict) and result.get("result", result).get("passed") is False:
            return 1
        if isinstance(result, list) and any(r.get("status", "match") != "match" for r in result):
            return 1
    except (ValueError, OSError, ImportError, KeyError, TypeError, sqlite3.Error, subprocess.SubprocessError) as e:
        print(f"Lab — {e}", file=sys.stderr)
        return 2
    return 0

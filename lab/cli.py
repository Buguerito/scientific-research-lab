"""Punto de entrada para el coordinador y para ejecuciones manuales."""
import argparse
import json
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

from . import formal, library, workflow as wf
from .store import project, read, save


def arguments():
    parser = argparse.ArgumentParser(prog="python -m lab")
    commands = parser.add_subparsers(required=True, dest="cmd")
    new = commands.add_parser("new")
    new.add_argument("id")
    new.add_argument("domain", choices=wf.DOMAINS)
    new.add_argument("question")
    new.add_argument("--mode", choices=wf.MODES, default="quick")
    new.add_argument("--parent")
    for name in ["submit", "status", "publish"]:
        p = commands.add_parser(name)
        p.add_argument("id")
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
    if a.cmd == "doctor":
        return {"python": sys.version.split()[0],
                "packages": {p: bool(find_spec(p)) for p in ("numpy", "sympy", "mpmath", "scipy", "torch")},
                "tools": {p: bool(formal.executable(p)) for p in
                          ("lean", "lake", "wolframscript", "git", "gh", "codex", "pdflatex", "bibtex")},
                "mathlib_checkout": Path("formal/.lake/packages/mathlib/Mathlib.lean").exists()}
    if a.cmd in ("new", "status", "submit", "publish"):
        d = project(a.id)
        if a.cmd == "new":
            parent = None
            if a.parent:
                parent = dict(id=a.parent, sha256=wf.state(project(a.parent))["parent"])
            wf.start(d, a.question, a.mode, a.domain, parent)
        if a.cmd == "submit":
            item = read(a.file)
            if a.events:
                from .evaluation import usage
                item.update(usage="measured", tokens=usage(a.events)["tokens"])
            wf.submit(d, item)
        if a.cmd == "publish":
            return wf.render(d)
        result = wf.state(d)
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
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        if isinstance(result, dict) and result.get("result", result).get("passed") is False:
            return 1
        if isinstance(result, list) and any(r.get("status", "match") != "match" for r in result):
            return 1
    except (ValueError, OSError, ImportError, KeyError, TypeError, subprocess.SubprocessError) as e:
        print(f"Lab — {e}", file=sys.stderr)
        return 2
    return 0

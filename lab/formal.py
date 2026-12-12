"""Comprueba una declaración Lean de confianza contra una especificación separada."""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .store import digest, read, require

ALLOWED = {"propext", "Quot.sound", "Classical.choice"}


def executable(name):
    local = Path(".lab/lean/bin") / (name + (".exe" if os.name == "nt" else ""))
    return str(local.resolve()) if local.exists() else shutil.which(name)


def axioms(output):
    matches = re.findall(r"'labResult' (does not depend on any axioms|depends on axioms:\s*\[[^]]*\])", output)
    require(len(matches) == 1, "informe de axiomas ausente o ambiguo")
    found = set()
    if matches[0].startswith("depends"):
        found = {a.strip() for a in matches[0].split("[")[1][:-1].split(",")}
    require(found <= ALLOWED, f"axiomas no permitidos {found - ALLOWED}")
    return sorted(found)


def check(folder):
    spec = read(folder / "statement.json")
    code = (folder / "Result.lean").read_text(encoding="utf-8")
    require(all(spec[x].strip() for x in ("type", "mapping", "original")), "especificación vacía")
    require("\n" not in spec["type"], "el tipo debe ocupar una línea")
    require(code.startswith("theorem labResult : ") and
            all(not x or x.startswith("  ") for x in code.splitlines()[1:]),
            "se admite un teorema labResult con cuerpo indentado")
    forbidden = r"#|\b(sorry\w*|admit|axiom|unsafe|run_tac|run_cmd|elab|macro|syntax|import|native_decide|set_option|initialize)\b"
    require(not re.search(forbidden, code + "\n" + spec["type"]), "construcción prohibida")
    lean = executable("lean")
    require(lean, "Lean ausente, el resultado queda pendiente")
    cmd = [lean]
    if spec["mathlib"]:
        lake = executable("lake")
        require(lake, "Lake ausente")
        cmd = [lake, "env", "lean"]
    module = spec.get("module", "Mathlib")
    require(re.fullmatch(r"Mathlib(?:\.[a-zA-Z0-9_]+)*", module), "módulo no válido")
    prefix = (f"import {module}\n" if spec["mathlib"] else "") + "set_option autoImplicit false\n"
    source = prefix + code + "\nexample : (" + spec["type"] + ") := labResult\n#print axioms labResult\n"
    env = dict(os.environ, PATH=str(Path(lean).parent) + os.pathsep + os.environ["PATH"])
    def run(*args):
        p = subprocess.run(cmd + list(args), cwd="formal", env=env, capture_output=True,
                           timeout=180, encoding="utf-8", errors="replace")
        require(p.returncode == 0, (p.stdout + p.stderr)[-1800:])
        return p.stdout
    version = run("--version").strip()
    require("version 4.34.1," in version, "versión de Lean distinta de la fijada")
    with tempfile.TemporaryDirectory(dir="formal") as tmp:
        f = Path(tmp).resolve() / "Check.lean"
        f.write_text(source, encoding="utf-8")
        report = axioms(run(str(f)))
    return {"type_checked": True, "axioms": report, "lean": version,
            "original": spec["original"], "mapping": spec["mapping"], "type": spec["type"],
            "sha256": digest([spec, source]), "semantic_review": "pending"}

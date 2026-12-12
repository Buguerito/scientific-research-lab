"""Expedientes locales de investigación. Las entregas se crean una sola vez."""
import hashlib
import json
import re
from pathlib import Path

STAGES = ("problem", "literature", "hypotheses", "methods", "derivation",
          "experiment", "counterexamples", "review", "formal", "publication")
KINDS = ("demostrado", "numérico", "conjetura", "experimental", "abierto")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, data):
    body = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False, sort_keys=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as out:
        out.write(body + "\n")


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def project(name, root=Path("research")):
    require(re.fullmatch(r"[a-z][a-z0-9-]{0,47}", name), "identificador inválido")
    path = root / name
    require(path.resolve().parent == root.resolve(), "ruta fuera de research")
    return path


def validate(claim):
    require(claim["kind"] in KINDS and claim["statement"].strip(), "afirmación inválida")
    if claim["kind"] == "demostrado":
        require(claim.get("complete") is True and claim.get("proof", "").strip()
                and claim.get("gaps") == [], "demostración incompleta")
    if claim["kind"] in ("numérico", "experimental"):
        require(claim.get("evidence", "").strip(), "falta evidencia")

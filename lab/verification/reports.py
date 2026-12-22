"""Persist one self-contained record per control, separate from sealed research."""
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import math
import re
from pathlib import Path
import platform
import uuid

import mpmath as mp
import numpy as np
import sympy as sp

from ..store import digest, project, require, save, read
from ..workflow import EVIDENCE_TYPES, contract

STATES = {"PASSED", "FAILED", "INCONCLUSIVE", "NOT_APPLICABLE", "NOT_RUN"}


def encode(x):
    if isinstance(x, np.ndarray):
        return dict(dtype=str(x.dtype), shape=list(x.shape), values=encode(x.tolist()))
    if isinstance(x, (mp.mpf, mp.mpc)):
        return {"mp": repr(x), "exact_tuple": str(getattr(x, "_mpf_", getattr(x, "_mpc_", None)))}
    if isinstance(x, (sp.Basic, sp.MatrixBase)):
        return {"expression": str(x), "srepr": sp.srepr(x)}
    if isinstance(x, np.generic):
        if x.dtype.itemsize > (16 if x.dtype.kind == "c" else 8):
            return {"dtype":str(x.dtype), "value":str(x)}
        return encode(x.item())
    if isinstance(x, complex):
        return {"real": encode(x.real), "imag": encode(x.imag)}
    if isinstance(x, float) and not math.isfinite(x):
        return {"nonfinite": str(x)}
    if isinstance(x, dict):
        if any(not isinstance(k,str) for k in x):
            return {"pairs":[[encode(k),encode(v)] for k,v in x.items()]}
        return {k:encode(v) for k,v in x.items()}
    if isinstance(x, (list, tuple)):
        return [encode(v) for v in x]
    return x


def result(status, obtained, expected=None, *, absolute_error=None, relative_error=None,
           tolerances=None, precision=None, limitations="", **details):
    require(status in STATES, "estado desconocido")
    return dict(status=status, expected=expected, obtained=obtained, absolute_error=absolute_error,
                relative_error=relative_error, tolerances=tolerances, precision=precision,
                limitations=limitations, details=details)


def report_root(folder):
    if folder.resolve().parent == Path("research").resolve():
        return project(folder.name, Path(".lab/verification"))
    return folder/".verification"


def evidence_type(method):
    if method.startswith("lab.verification.symbolic."):
        return "SYMBOLIC"
    if method.startswith(("lab.verification.numerical.","lab.verification.spectral.")):
        return "NUMERICAL"
    return None


def linked(folder, ref):
    rows = []
    source = folder/ref.split("#")[0]
    for path in report_root(folder).glob("*.json"):
        r = read(path)
        if r.get("claim_id")!=ref:
            continue
        receipt = path.with_suffix(".sha256")
        if not receipt.exists() and "attempt" not in r:
            continue
        checksum = hashlib.sha256(path.read_bytes()).hexdigest()
        require(r["project_id"]==folder.name and r["verification_id"]==path.stem and
                receipt.exists() and receipt.read_text().strip()==checksum and
                r["claim_hash"]==hashlib.sha256(source.read_bytes()).hexdigest(),
                "verificación alterada o desvinculada")
        rows.append(dict(r,sha256=checksum,evidence=str(path)))
    return sorted(rows,key=lambda x:(x.get("attempt",0),x["date"],x["verification_id"]))


def attempt(folder,ref,method,inputs,domain,assumptions,kind,change):
    from ..workflow import state
    from ..adaptive import journal
    s=state(folder)
    match=re.fullmatch(r"v([1-9][0-9]*)/(derivation|experiment)\.json#/claims/(0|[1-9][0-9]*)",ref)
    require(match and any(n==int(match[1]) and item["stage"]==match[2]
                          and int(match[3])<len(item["claims"])
                          for n,item in journal(folder,s)), "claim_id desconocido")
    p=s["records"]["problem"]
    cfg=p.get("contract") or contract(p["mode"])
    prior=[r for r in linked(folder,ref) if r.get("evidence_type",evidence_type(r["method"]))==kind]
    signature=digest(encode([method,inputs,domain,assumptions]))
    require(len(prior)<cfg["max_attempts"],"intentos agotados, decisión humana")
    require(all(r.get("request_hash")!=signature for r in prior),"intento idéntico, reutiliza la evidencia")
    if prior:
        require(isinstance(change,str) and change.strip(),"indica diagnóstico y modificación concreta")
    return dict(attempt=len(prior)+1,max_attempts=cfg["max_attempts"],owner=match[2],
                request_hash=signature,change=change,
                previous=prior[-1]["verification_id"] if prior else None,
                claim_hash=hashlib.sha256((folder/ref.split("#")[0]).read_bytes()).hexdigest())


def record(project_id, method, inputs, outcome, *, assumptions, domain, claim_id=None,
           kind=None, change=None, case_folder=None):
    require(domain.strip() and assumptions.strip() and outcome["status"] in STATES,
            "indicar dominio, supuestos y estado")
    folder=case_folder or project(project_id)
    require(case_folder is None or folder.name==project_id,"expediente incorrecto")
    root=report_root(folder)
    kind=kind or evidence_type(method)
    require(kind in EVIDENCE_TYPES and (not evidence_type(method) or kind==evidence_type(method)),
            "especifica un tipo de evidencia compatible")
    uid = uuid.uuid4().hex
    path = root / (uid + ".json")
    code = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in Path(__file__).parent.glob("*.py")}
    data = encode(dict(verification_id=uid, project_id=project_id, claim_id=claim_id,evidence_type=kind,
                       method=method, inputs=inputs, assumptions=assumptions, domain=domain,
                       evidence=str(path), date=datetime.now(timezone.utc).isoformat(),
                       code_version=digest(code), modules=code, python=platform.python_version(),
                       platform=platform.platform(),
                       dependencies={k:version(k) for k in ("numpy","sympy","scipy","mpmath")},
                       **outcome))
    if claim_id is not None and (folder/"problem.json").exists():
        data.update(attempt(folder,claim_id,method,inputs,domain,assumptions,kind,change))
        if data["status"] in ("FAILED","INCONCLUSIVE","NOT_RUN"):
            data["decision"] = ("RETURN_TO_OWNER" if data["attempt"]<data["max_attempts"]
                                else "INCONCLUSIVE" if data["status"]=="INCONCLUSIVE" else "BLOCKED")
    save(path, data)
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    with path.with_suffix(".sha256").open("x",encoding="ascii") as stream:
        stream.write(checksum+"\n")
    return dict(verification_id=uid, method=method, status=data["status"],
                evidence=str(path), sha256=checksum)


def run(project_id, check, *, domain, assumptions, claim_id=None, kind=None, change=None,
        case_folder=None, **inputs):
    """Only trusted Python callables. No execution of strings or file contents."""
    method=check.__module__+"."+check.__name__
    folder=case_folder or project(project_id)
    if claim_id is not None and (folder/"problem.json").exists():
        attempt(folder,claim_id,method,inputs,domain,assumptions,kind or evidence_type(method),change)
    try:
        outcome=check(**inputs)
    except (ArithmeticError,RuntimeError,ValueError) as exc:
        outcome=result("INCONCLUSIVE",None,limitations=f"{type(exc).__name__}: {exc}")
    return record(project_id,method,inputs,outcome,domain=domain,assumptions=assumptions,
                  claim_id=claim_id,kind=kind,change=change,case_folder=case_folder)

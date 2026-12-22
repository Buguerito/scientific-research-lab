"""Local previews. Original bytes are the authority, never the tool's rendering."""
import ast
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from uuid import uuid4

from . import cops_install as cops
from .store import read, save, require

OPS = ("symbol", "find", "tests", "git", "full", "recover")
ROOT = Path(".lab/evidence")


def evidence():
    require(ROOT.resolve() == Path.cwd() / ROOT, "destino redirigido")
    folder = ROOT / uuid4().hex
    folder.mkdir(parents=True, mode=0o700)
    return folder


def source(path):
    p = Path(path)
    require(not p.drive and not p.root and ".." not in p.parts
            and all(not x.startswith(".") and ":" not in x for x in p.parts)
            and p.suffix.lower() in {".py", ".md", ".txt", ".log", ".json", ".jsonl",
                                     ".csv", ".lean", ".toml", ".yaml", ".tex"}
            and p.resolve() == Path.cwd() / p and p.is_file(), "archivo local inválido")
    return p.read_bytes()


def invoke(args, cwd):
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "LANG") if k in os.environ}
    rg = shutil.which("rg")
    env["PATH"] = str(Path(rg).resolve().parent) if rg else ""
    env.update(HOME=str(cwd), USERPROFILE=str(cwd), XDG_STATE_HOME=str(cwd),
               TEMP=str(cwd), TMP=str(cwd), COPS_SOURCE_CACHE="0")
    return subprocess.run([sys.executable, "-I", "-B", "-S", str(cops.HOME.resolve() / "cops.py"),
                           *args], cwd=cwd, env=env, capture_output=True, timeout=12)


def select(lines, op, query):
    if op == "symbol":
        require(re.fullmatch(r"[A-Za-z_]\w*", query), "símbolo inválido")
        try:
            tree = ast.parse("\n".join(lines))
        except SyntaxError as exc:
            raise ValueError(f"Python inválido en línea {exc.lineno}, usa find") from exc
        matches = [n for n in ast.walk(tree) if isinstance(n, (ast.ClassDef, ast.FunctionDef,
                   ast.AsyncFunctionDef)) and n.name == query]
        require(len(matches) == 1, "símbolo ambiguo o ausente")
        node = matches[0]
        start = min([node.lineno] + [d.lineno for d in node.decorator_list])
        return list(range(start, node.end_lineno + 1)), ["29", "-r0", query]
    require(re.fullmatch(r"[\w.][\w .:=+-]{0,100}", query), "literal inválido")
    terms = ("FAIL", "ERROR", "Ran ", "WARNING", "skipped=") if op == "tests" else (query,)
    hits = [i for i, line in enumerate(lines, 1) if any(term in line for term in terms)]
    return sorted({j for i in hits for j in range(max(1, i-2), min(len(lines), i+2)+1)}), [
        "10", "-F", "-C2", query]


def faithful(view, lines, indices, symbol):
    """Validate every line and range, including duplicated values and whitespace."""
    chunks = view.removesuffix("\n").split("\n")
    seen = []
    pos = 0
    while pos < len(chunks):
        header = re.fullmatch(r"(\d+)-(\d+)" if symbol else r"@@(\d+)-(\d+):[\d,]+", chunks[pos])
        if not header:
            return False
        a, b = map(int, header.groups())
        pos += 1
        if not 1 <= a <= b <= len(lines) or chunks[pos:pos+b-a+1] != lines[a-1:b]:
            return False
        seen.extend(range(a, b+1))
        pos += b-a+1
    return seen == indices


def preview(raw, op, query, origin, native=False, folder=None, *, pilot=False, **metadata):
    folder = folder or evidence()
    path = folder / ("input.py" if op == "symbol" else "input.txt")
    if not (op in ("tests", "git") and path.is_file()):
        with path.open("xb") as stream:
            stream.write(raw)
    info = dict(origin=origin, sha256=hashlib.sha256(raw).hexdigest(), operation=op,
                query=query, original=str(path), **metadata)
    save(folder / "source.json", info)
    if op == "full":
        return dict(info, backend="original", view=raw.decode("utf-8-sig"))
    lines = raw.decode("utf-8-sig").split("\n")
    lines = [line.removesuffix("\r") for line in lines]
    if lines[-1] == "":
        lines.pop()
    indices, args = select(lines, op, query)
    if op == "git" or (op == "tests" and metadata.get("exit_code")):
        if len(raw) <= 5600:
            indices = list(range(1, len(lines)+1))
    baseline = "\n".join(f"{i}:{lines[i-1]}" for i in indices)
    backend, reason, view = "native", "short_or_sparse", baseline
    attempts = 0
    minimum = 6 if pilot else 24
    if not native and len(indices) >= minimum and len(baseline) <= 6500 and op in ("symbol","find"):
        try:
            reason = "missing_or_modified"
            if cops.verify():
                attempts = 1
                proc = invoke([*args, path.name], folder.resolve())
                (folder / "stdout").write_bytes(proc.stdout)
                (folder / "stderr").write_bytes(proc.stderr)
                candidate = proc.stdout.decode()
                reason = "incomplete_or_costly"
                if (not proc.returncode and not proc.stderr
                        and len(baseline) - len(candidate) >= (1 if pilot else 48)
                        and faithful(candidate, lines, indices, op == "symbol")):
                    backend, reason, view = "cops", "verified", candidate.removesuffix("\n")
        except (OSError, UnicodeError, subprocess.TimeoutExpired):
            reason = "unavailable"
    if len(view) > 6500:
        view, reason = "Acota la consulta o abre el original.", "too_large"
    if not indices:
        view = "Sin coincidencias. Consulta el original si necesitas más contexto."
    result = dict(info, backend=backend, reason="forced_native" if native else reason,
                  cops_attempts=attempts, revision=cops.SHA if attempts else None,
                  selected_lines=len(indices), view=view)
    save(folder / "preview.json", result)
    return result


def execute(op, path=None, query=None, native=False):
    if op == "recover":
        require(path and re.fullmatch("[a-f0-9]{32}", path) and not query, "ID de evidencia inválido")
        folder = ROOT / path
        require(folder.resolve() == Path.cwd() / folder, "destino redirigido")
        manifest = folder / "source.json"
        require(manifest.resolve() == Path.cwd() / manifest, "registro redirigido")
        info = read(manifest)
        file = folder / ("input.py" if info["operation"] == "symbol" else "input.txt")
        require(file.resolve() == Path.cwd() / file, "archivo redirigido")
        raw = file.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == info["sha256"], "evidencia modificada")
        return dict(info, backend="original", view=raw.decode("utf-8-sig"))
    if op not in ("tests", "git"):
        require(op in OPS and path and (query or op == "full"), "indica archivo y consulta")
        return preview(source(path), op, query, path, native)
    require(not path and not query, "operación sin argumentos")
    cmd = ([sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-v"] if op == "tests"
           else ["git", "--no-pager", "diff", "--no-ext-diff", "--no-textconv", "--stat"])
    folder = evidence()
    start = time.monotonic()
    with (folder / "input.txt").open("xb") as out:
        status = subprocess.run(cmd, stdout=out, stderr=subprocess.STDOUT).returncode
    raw = (folder / "input.txt").read_bytes()
    return preview(raw, op, "Ran " if op == "tests" else "changed", op, native, folder,
                   command=cmd, seconds=time.monotonic()-start, exit_code=status,
                   passed=status == 0)

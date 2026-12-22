"""Paired synthetic tool replay. Answers never become executable code."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from lab.compact import preview
from lab.store import save, read, require

CHEB = """def chebyshev(n):
    x = np.cos(np.pi*np.arange(n+1)/n)
    c = np.ones(n+1)
    c[0] = c[-1] = 2
    c *= (-1.)**np.arange(n+1)
    dx = x[:,None]-x[None,:]
    D = (c[:,None]/c[None,:])/(dx+np.eye(n+1))
    D -= np.diag(D.sum(axis=1))
    return D, x
"""
NET = """class Filter(nn.Module):
    def __init__(self):
        super().__init__()
        self.inp = nn.Linear(4, 16)
        self.act = nn.GELU()
        self.out = nn.Linear(16, 2, bias=False)

    def forward(self, x):
        y = self.act(self.inp(x))
        return self.out(y)
"""
QEP = """def linearize(M, C, K):
    # (lambda**2 M + lambda C + K)u=0; z=(u,lambda*u)
    I = np.eye(len(M))
    O = np.zeros_like(I)
    A = np.block([[O, I],
                  [K, -C]])
    B = np.block([[I, O],
                  [O, M]])
    return A, B
"""
QNM = """toy mode l=2, n=0
units 1/M
QNM N=24 0.37360-0.08900j
QNM N=48 0.373670-0.088963j
QNM N=96 0.373671-0.088962j
residual=3.010000000000000000000000000001e-18
warning: no proof of asymptotic stability
"""
HISTORY = """# synthetic run
seed=13
run42.grid=192
run42.residual=4.000000000000000000000000007e-29
run42.status=unstable
run42.accepted=false
warning: negative result
end
"""
FAIL = """import unittest
class Check(unittest.TestCase):
    def test_scale(self):
        self.assertEqual(2**3, 9)
if __name__ == '__main__':
    unittest.main(verbosity=2)
"""


def fixtures(out):
    import numpy as np
    import torch.nn as nn
    from scipy.linalg import eigvals
    # These are fixed local fixtures, never a model response.
    scope = dict(np=np, nn=nn)
    exec(CHEB + NET + QEP, scope)
    D, x = scope["chebyshev"](4)
    require(np.max(abs(D @ x**3 - 3*x**2)) < 1e-12, "Chebyshev")
    require(sum(p.numel() for p in scope["Filter"]().parameters()) == 112, "architecture")
    A, B = scope["linearize"](np.eye(1), np.zeros((1,1)), np.eye(1))
    require(np.allclose(np.sort(eigvals(A,B)), [-1,1]), "QEP defect")
    A[1,0] = -1
    require(np.allclose(abs(eigvals(A,B).imag), 1), "QEP fix")
    failure = subprocess.run([sys.executable, "-I", "-c", FAIL], stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT)
    require(failure.returncode == 1 and b"AssertionError" in failure.stdout, "unittest")
    (out / "failure.log").write_bytes(failure.stdout)
    save(out / "matrix.json", dict(D=D.tolist(), x=x.tolist()))
    return [
        (CHEB, "symbol", "chebyshev", "Implementa la matriz para n=2 y devuelve solo las 9 entradas por filas separadas por comas.", "1.5,-2,0.5,0.5,0,-0.5,-0.5,2,-1.5"),
        (QEP, "symbol", "linearize", "Para A z=lambda B z, indica el bloque inferior izquierdo correcto de A.", "-K"),
        (QNM, "find", "QNM", "¿Módulo del último cambio inferior a 2e-6? Responde si o no.", "si"),
        (NET, "symbol", "Filter", "Número de parámetros entrenables.", "112"),
        (failure.stdout.decode(), "find", "test_scale", "Indica método fallido y valor real separados por coma.", "test_scale,8"),
        (HISTORY, "find", "run42", "Recupera residuo literal y estado separados por coma.", "4.000000000000000000000000007e-29,unstable")]


def model(prompt, path):
    with tempfile.TemporaryDirectory() as tmp:
        cmd = ["codex", "exec", "--ignore-user-config", "--ephemeral", "-s", "read-only",
               "--skip-git-repo-check", "-m", "gpt-6-luna", "-c", "model_reasoning_effort=medium",
               "--json", "-"]
        proc = subprocess.run(cmd, cwd=tmp, input=prompt.encode(), capture_output=True, timeout=180)
    (path / "events.jsonl").write_bytes(proc.stdout)
    events = [json.loads(x) for x in proc.stdout.splitlines()]
    require(not proc.returncode and events[-1]["type"] == "turn.completed", "Codex incomplete")
    usage = events[-1]["usage"]
    items = [e["item"] for e in events if e["type"] == "item.completed"]
    answer = [x["text"] for x in items if x["type"] == "agent_message"][-1]
    return dict(answer=answer, usage=usage, calls=sum(x["type"] not in
                ("agent_message","reasoning") for x in items))


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    for i, (data, op, key, task, expected) in enumerate(read(out/"cases.json")):
        for group in ("AB" if i%2 == 0 else "BA"):
            file = out/f"{i+1}{group}.json"
            if file.exists():
                continue
            t = time.perf_counter()
            result = preview(data.encode(), op, key, f"fixture-{i+1}", group=="A", pilot=True)
            elapsed = time.perf_counter()-t
            prompt = "Sin herramientas ni explicaciones devuelve solo el resultado. "+task+"\n"+result["view"]
            folder = Path(result["original"]).parent
            (folder/"prompt.txt").write_bytes(prompt.encode())
            ans = model(prompt, folder)
            actual = ans["answer"].strip().replace(" ","").replace("−","-")
            correct = actual.lower().replace("í","i") == expected.lower()
            if i == 0:
                try:
                    correct = list(map(float, actual.split(","))) == list(map(float, expected.split(",")))
                except ValueError:
                    correct = False
            row = dict(**ans, task=i+1, group=group, correct=correct, backend=result["backend"],
                       seconds=time.perf_counter()-t, tool_seconds=elapsed, sha256=result["sha256"],
                       original=result["original"], chars=len(result["view"]), attempts=result["cops_attempts"])
            save(file,row)
            print(file, correct, result["backend"], row["chars"], flush=True)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(parents=True, exist_ok=True)
    if not (root/"cases.json").exists():
        save(root/"cases.json",fixtures(root))
    main(root)

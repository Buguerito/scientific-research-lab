"""Experimentos pequeños con controles independientes y datos sintéticos."""
import math
import platform
import time
from importlib.metadata import version
from pathlib import Path

import mpmath as mp
import numpy as np
import sympy as sp
from scipy.integrate import quad
from scipy.special import expit, iv, ndtr

from .store import digest


def mathematics(seed):
    n, k = sp.symbols("n k", integer=True, nonnegative=True)
    f = n * (n + 1) * (2 * n + 1) / 6
    residual = sp.expand(f.subs(n, n+1) - f - (n+1)**2)
    direct = sp.simplify(sp.summation(k*k, (k, 0, n)) - f)
    wrong = next(i for i in range(10) if f.subs(n, i) != i*(i+1)//2)
    return dict(kind="demostración candidata", formula=str(f), base=int(f.subs(n, 0)),
                residual=str(residual), independent=str(direct), counterexample=wrong,
                passed=bool(f.subs(n, 0) == residual == direct == 0 and wrong == 2))


def physics(seed):
    # u_t = u_xx en [0,2π), u(x,0) = exp(cos x). Referencia de Fourier–Bessel.
    t = 0.08
    errors, mass = [], []
    for size in (8, 16, 32):
        x = np.arange(size) * 2*np.pi / size
        u = np.exp(np.cos(x))
        k = np.fft.fftfreq(size, 1/size)
        v = np.fft.ifft(np.fft.fft(u)*np.exp(-t*k*k)).real
        exact = iv(0, 1) + sum(2*iv(m, 1)*np.cos(m*x)*np.exp(-t*m*m) for m in range(1, 41))
        errors.append(float(abs(exact-v).max()))
        mass.append(float(abs(v.mean()-u.mean())))
    return dict(kind="numérico", t=t, grid=[8, 16, 32], linf=errors, mass_drift=mass,
                passed=errors[2] < errors[1] < errors[0] and errors[2] < 1e-12 and max(mass) < 1e-12)


def finance(seed):
    # Call europea a un año sin dividendos. Precios sintéticos en unidades monetarias.
    s, strike, r, sigma = 100., 100., 0.05, 0.2
    d1 = (math.log(s/strike) + r + sigma*sigma/2)/sigma
    value = float(s*ndtr(d1) - strike*math.exp(-r)*ndtr(d1-sigma))
    def payoff(z):
        return np.maximum(s*np.exp(-sigma**2/2 + sigma*z) - strike*np.exp(-r), 0.)
    cutoff = sigma - d1
    integral = quad(lambda z: payoff(z)*math.exp(-z*z/2)/math.sqrt(2*math.pi),
                    cutoff, 12, epsabs=1e-12)[0]
    with mp.workdps(50):
        phi = lambda x: (1 + mp.erf(x/mp.sqrt(2)))/2
        high = 100*(phi(mp.mpf("0.35")) - mp.exp(mp.mpf("-0.05"))*phi(mp.mpf("0.15")))
        reference = mp.nstr(high, 40)
    z = np.random.default_rng(seed).normal(size=50000)
    pairs = (payoff(z) + payoff(-z))/2
    mc = float(pairs.mean())
    se = float(pairs.std(ddof=1)/math.sqrt(len(pairs)))
    return dict(kind="numérico", analytic=value, mpmath=reference, quadrature=integral, pairs=len(pairs),
                mc=mc, standard_error=se, ci95=[mc-1.96*se, mc+1.96*se],
                passed=abs(value-float(reference)) < 1e-12 and abs(value-integral) < 1e-10 and abs(value-mc) < 5*se)


def ai(seed, torch_backend=False):
    # Dos clases gaussianas. Partición antes de estimar normalización o pesos.
    scores, baselines = [], []
    for j in range(3):
        rng = np.random.default_rng(seed+j)
        y = rng.integers(2, size=1200).astype(float)
        x = rng.normal(size=(1200, 4))
        x[:, 0] += (2*y-1)*1.5
        x = (x-x[:800].mean(0))/x[:800].std(0)
        X, Y = x[:800], y[:800]
        if torch_backend:
            import torch
            t, target = torch.from_numpy(X), torch.from_numpy(Y)
            w = torch.zeros(4, dtype=torch.float64, requires_grad=True)
            for _ in range(100):
                logits = t @ w
                loss = (torch.logaddexp(torch.zeros_like(logits), logits)-target*logits).mean()
                loss.backward()
                with torch.no_grad():
                    w -= 0.2*w.grad
                    w.grad.zero_()
            weights = w.detach().numpy()
        else:
            weights = np.zeros(4)
            for _ in range(100):
                weights -= 0.2 * (X.T @ (expit(X @ weights)-Y))/len(Y)
        scores.append(float(((x[800:] @ weights > 0) == y[800:]).mean()))
        baselines.append(float(((Y.mean() > 0.5) == y[800:]).mean()))
    return dict(kind="experimental", accuracy=scores, majority=baselines,
                passed=all(a > b+0.25 for a, b in zip(scores, baselines)))


CASES = {"math": mathematics, "physics": physics, "finance": finance, "ai": ai,
         "torch": lambda seed: ai(seed, True)}


def run(case, seed=42):
    start = time.perf_counter()
    result = CASES[case](seed)
    deps = ["numpy", "scipy", "sympy", "mpmath"] + (["torch"] if case == "torch" else [])
    return dict(case=case, seed=seed, result=result, sha256=digest(result),
                code_sha256=digest(Path(__file__).read_text(encoding="utf-8")),
                python=platform.python_version(), system=platform.system(),
                versions={d: version(d) for d in deps}, seconds=time.perf_counter()-start)

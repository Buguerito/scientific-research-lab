"""Run built-in software controls. Never submit or publish a research claim."""
import argparse
import json
import numpy as np
import sympy as sp
from . import numerical as num, spectral as spec, symbolic as sym
from .reports import run


def controls(project_id, wolfram=False):
    rows = []
    def add(check, domain, assumptions, **kwargs):
        rows.append(run(project_id, check, domain=domain, assumptions=assumptions, **kwargs))

    # Radial part in coordinates (t,r), signature -+, mass scaled to one.
    r,t = sp.symbols("r t", positive=True)
    f = 1-2/r
    tortoise = r+2*sp.log(r/2-1)
    add(sym.identity,"r>2, t>0","M=1, Schwarzschild exterior",
        lhs=sp.diff(tortoise,r),rhs=1/f)
    u = sp.sin(t)*sp.sin(tortoise)
    add(sym.identity,"r>2, t>0","Reduced free radial wave, zero potential, M=1",
        lhs=f*sp.diff(f*sp.diff(u,r),r),rhs=sp.diff(u,t,2))
    # Static, massless l=0 scalar in Schwarzschild.
    add(sym.identity,"r>2","M=1, static scalar l=0",
        lhs=sp.diff(r**2*f*sp.diff(sp.log(f),r),r),rhs=0)
    from sympy.physics.units import meter, second, newton, kilogram
    add(sym.dimensions,"SI","F=m a",lhs=newton,rhs=kilogram*meter/second**2)
    add(num.sensitivity,"R^2","perturbation along second axis",matrix=[[1,0],[0,0.01]],
        rhs=[1,0],change=[0,1e-6],max_gain=100.01)
    add(spec.resolvent_probe,"complex","Jordan block with large off-diagonal",
        A=[[0,1e6],[0,0]],points=[1,10],epsilon=1e-5,expected_inside=[True,False])
    for n in (4,8,16):
        x,D = spec.chebyshev(n)
        add(num.compare,"[-1,1]",f"Chebyshev-Lobatto n={n}, monomials 0..n",
            actual=np.stack([D@x**k for k in range(n+1)]),
            reference=np.stack([np.zeros_like(x)]+[k*x**(k-1) for k in range(1,n+1)]),
            atol=2e-11,rtol=0)
    add(num.convergence,"h>0","manufactured second-order errors",
        errors=[0.04,0.01,0.0025],steps=[0.2,0.1,0.05],min_order=1.999)
    add(num.high_precision,"decimal","fixed reference at 60 digits",
        actual="1.0000000000000000000000000000000000000001", reference="1",atol="1e-39",dps=60)
    add(spec.eigenpair,"complex","scalar polynomial 1+lambda^2",
        coefficients=[[[1]],[[0]],[[1]]],value=1j,vector=[1],tol=1e-13)
    # Independent descriptor: x'=v, v'=-w, 0=x-w.
    A = np.array([[0,1,0],[0,0,-1],[1,0,-1]])
    B = np.diag([1,1,0])
    add(spec.equivalent,"finite roots","x''+x=0, algebraic constraint w=x",
        left=[[[1]],[[0]],[[1]]],right=[-A,B],atol=1e-12,rtol=0)
    if wolfram:
        add(sym.wolfram_control,"real","local kernel only")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project_id")
    parser.add_argument("--wolfram", action="store_true")
    args = parser.parse_args()
    rows = controls(args.project_id,args.wolfram)
    print(json.dumps(rows,indent=2))
    raise SystemExit(0 if all(r["status"]=="PASSED" for r in rows) else 1)

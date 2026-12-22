"""Small dense systems. Coefficients in increasing order of lambda."""
import numpy as np
from scipy import linalg as la
from scipy.optimize import linear_sum_assignment
from .reports import result
from .numerical import compare


def chebyshev(n):
    if type(n) is not int or n<1:
        raise ValueError("grado positivo")
    x = np.cos(np.pi*np.arange(n+1)/n)
    c = (-1.)**np.arange(n+1)
    c[[0,-1]] *= 2
    D = np.divide(c[:,None]/c[None,:], x[:,None]-x[None,:]+np.eye(n+1))
    D -= np.diag(D.sum(axis=1))
    return x,D


def matrices(coefficients):
    C = np.asarray(coefficients,complex)
    if (C.ndim!=3 or C.shape[0]<2 or C.shape[1]!=C.shape[2] or not C.size
            or not np.isfinite(C).all()):
        raise ValueError("coeficientes cuadrados finitos de igual dimensión")
    return C


def linearize(coefficients):
    C = matrices(coefficients)
    n = C.shape[1]
    m = (len(C)-1)*n
    A, B = np.zeros((m,m),complex), np.eye(m,dtype=complex)
    A[:-n,n:] = np.eye(m-n)
    A[-n:] = -np.hstack(C[:-1])
    B[-n:,-n:] = C[-1]
    return A,B


def eigenpair(coefficients, value, vector, tol, boundary=None):
    C = matrices(coefficients)
    x = np.asarray(vector,complex)
    if x.shape!=(C.shape[1],) or not np.isfinite(tol) or tol<0:
        raise ValueError("vector o tolerancia inválidos")
    if not np.isfinite(value) or not np.isfinite(x).all() or not la.norm(x):
        return result("FAILED",x,0,limitations="Autopar no finito o vector nulo")
    with np.errstate(over="ignore",invalid="ignore"):
        P,scale = C[-1],la.norm(C[-1],2)
        for M in C[-2::-1]:
            P = value*P+M
            scale = abs(value)*scale+la.norm(M,2)
        r = P@x
        den = scale*la.norm(x)
    if not np.isfinite(den) or not np.isfinite(r).all() or not np.isfinite(P).all() or den==0:
        return result("INCONCLUSIVE",r,0,limitations="Normalización degenerada o desbordamiento")
    eta = la.norm(r)/den
    bc = 0 if boundary is None else la.norm(np.asarray(boundary)@x)/la.norm(x)
    return result("PASSED" if max(eta,bc)<=tol else "FAILED", r,0,
                  absolute_error=la.norm(r),relative_error=eta,tolerances={"tol":tol},
                  precision="complex128",boundary_residual=bc,backward_error=eta,
                  limitations="Error hacia atrás normwise. No acota error directo en problemas no normales.")


def spectrum(coefficients):
    A,B = linearize(coefficients)
    alpha,beta = la.eigvals(A,B,homogeneous_eigvals=True)
    infinity = (beta==0)&(alpha!=0)
    ambiguous = (beta==0)&(alpha==0)
    with np.errstate(over="ignore",invalid="ignore"):
        finite = alpha[beta!=0]/beta[beta!=0]
    return dict(finite=finite,infinite=int(infinity.sum()),indeterminate=int(ambiguous.sum()),
                alpha=alpha,beta=beta)


def match(reference, candidates, atol, rtol):
    a,b = np.asarray(reference,complex),np.asarray(candidates,complex)
    if a.ndim!=1 or b.ndim!=1 or a.size!=b.size or not a.size:
        return result("INCONCLUSIVE",b,a,limitations="Ramas sin correspondencia. Revisar modos espurios.")
    if not np.isfinite([a,b]).all():
        return result("FAILED",b,a,limitations="Separar primero modos infinitos")
    distance = abs(a[:,None]-b[None,:])
    if not np.isfinite(distance).all():
        return result("INCONCLUSIVE",b,a,limitations="Distancia no representable")
    allowed = distance <= atol + rtol*abs(a[:,None])
    _,idx = linear_sum_assignment(distance/max(1,distance.max())+(len(a)+1)*(~allowed))
    answer = compare(b[idx],a,atol,rtol)
    answer["details"].update(permutation=idx,unstable_if_exp_minus_iwt=b[b.imag>0])
    answer["limitations"] += ". Emparejamiento por distancia, no identifica ramas físicas en cruces."
    return answer


def equivalent(left, right, atol, rtol):
    x,y = spectrum(left),spectrum(right)
    if x["indeterminate"] or y["indeterminate"]:
        return result("INCONCLUSIVE",y,x,limitations="Lápiz singular con pares 0/0")
    answer = match(x["finite"],y["finite"],atol,rtol)
    answer["details"].update(left=x,right=y)
    answer["limitations"] += " Compara solo espectros finitos, sin demostrar equivalencia de operadores."
    return answer


def resolvent_probe(A, points, epsilon, expected_inside=None):
    A = np.asarray(A,complex)
    if A.ndim!=2 or A.shape[0]!=A.shape[1] or not A.size or epsilon<=0 or not np.isfinite(epsilon):
        raise ValueError("matriz o epsilon inválidos")
    mins = np.array([la.svdvals(z*np.eye(len(A))-A)[-1] for z in points])
    if not len(mins):
        return result("NOT_APPLICABLE",[],limitations="Sin puntos de sondeo")
    inside = mins<=epsilon
    status = "INCONCLUSIVE" if expected_inside is None else (
        "PASSED" if np.array_equal(inside,expected_inside) else "FAILED")
    return result(status,inside,expected_inside,precision="complex128",inside=inside,sigma_min=mins,
                  limitations="Sondeo de sigma mínima en norma 2, no reconstruye el contorno completo.")

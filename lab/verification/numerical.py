import numpy as np
import mpmath as mp
from .reports import result


def compare(actual, reference, atol, rtol):
    """Maximum errors for the report, componentwise tolerance for the verdict."""
    a, b = map(np.asarray, (actual,reference))
    if (a.shape != b.shape or not a.size or min(atol,rtol)<0
            or not np.isfinite([atol,rtol]).all()):
        raise ValueError("formas, tamaño o tolerancias inválidos")
    meta = dict(tolerances=dict(atol=atol,rtol=rtol), precision=str(np.result_type(a,b,1.0)))
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        return result("FAILED", a, b, limitations="Datos no finitos", **meta)
    if any(x.dtype.kind in "iu" and (np.any(x>2**53) or np.any(x<-(2**53))) for x in (a,b)):
        return result("INCONCLUSIVE",a,b,limitations="Enteros fuera del intervalo exacto de float64",**meta)
    dtype = np.result_type(a,b,np.float64)
    meta["precision"] = str(dtype)
    a,b = a.astype(dtype), b.astype(dtype)
    with np.errstate(over="ignore",invalid="ignore",divide="ignore"):
        error = np.abs(a-b)
        scale = np.abs(b)
        limit = atol + rtol*scale
        relative = np.divide(error,scale,out=np.zeros_like(error),where=scale!=0)
    if not (np.isfinite(error).all() and np.isfinite(limit).all() and np.isfinite(scale).all()):
        return result("INCONCLUSIVE",a,b,limitations="Desbordamiento en la comparación",**meta)
    return result("PASSED" if np.all(error<=limit) else "FAILED",a,b,**meta,
                  absolute_error=error.max(), relative_error=None if np.any(scale==0) else relative.max(),
                  limitations="Error relativo global indefinido si alguna referencia es cero")


def high_precision(actual, reference, atol, dps):
    if not all(isinstance(v,str) for v in (actual,reference,atol)) or dps<16:
        raise ValueError("usar cadenas decimales y al menos 16 dígitos")
    with mp.workdps(dps):
        a,b,t = map(mp.mpf,(actual,reference,atol))
        if not mp.isfinite(t) or t<0:
            raise ValueError("tolerancia inválida")
        err = abs(a-b)
        return result("PASSED" if mp.isfinite(err) and err<=t else "FAILED",
                      actual, reference, absolute_error=mp.nstr(err,dps),
                      relative_error=mp.nstr(err/abs(b),dps) if b else None,
                      precision=dps,tolerances={"atol":atol},
                      limitations="Diferencia en la precisión indicada, sin certificado de redondeo")


def convergence(errors, steps, min_order):
    e,h = np.asarray(errors,float),np.asarray(steps,float)
    if e.ndim!=1 or e.size<3 or h.shape!=e.shape or not np.isfinite(min_order):
        raise ValueError("al menos tres errores y pasos")
    if not np.isfinite([e,h]).all() or np.any(e<0):
        return result("FAILED",e, min_order, limitations="Errores o pasos inválidos")
    if np.any(h<=0) or np.any(np.diff(h)>=0) or np.any(e==0):
        return result("INCONCLUSIVE",e,min_order,limitations="Revisar pasos o piso de precisión")
    with np.errstate(divide="ignore",invalid="ignore"):
        orders = np.diff(np.log(e))/np.diff(np.log(h))
    if not np.isfinite(orders).all():
        return result("INCONCLUSIVE",orders,min_order, limitations="Pasos indistinguibles")
    return result("PASSED" if np.all(orders>=min_order) else "FAILED",orders,min_order,
                  precision="float64",limitations="Orden observado. No separa por sí solo truncamiento y redondeo.")


def sensitivity(matrix, rhs, change, max_gain):
    """Observed relative response to one RHS perturbation, not a worst-case bound."""
    A,b,d = (np.asarray(x,complex) for x in (matrix,rhs,change))
    if (b.ndim!=1 or d.shape!=b.shape or A.shape!=(b.size,b.size) or not b.size
            or not np.isfinite(max_gain) or max_gain<0):
        raise ValueError("formas o umbral inválidos")
    if not all(np.isfinite(v).all() for v in (A,b,d)):
        return result("FAILED",None,max_gain,limitations="Datos no finitos")
    norm = np.linalg.norm
    try:
        cond = np.linalg.cond(A)
        x = np.linalg.solve(A,b)
        dx = np.linalg.solve(A,d)
    except np.linalg.LinAlgError:
        return result("INCONCLUSIVE",None,max_gain,limitations="Sistema singular")
    scales = np.array([cond,norm(b),norm(d),norm(x),norm(dx)])
    if not np.isfinite(scales).all() or np.any(scales==0):
        return result("INCONCLUSIVE",None,max_gain,condition=cond,limitations="Escala degenerada")
    gain = (norm(dx)/norm(x))/(norm(d)/norm(b))
    return result("PASSED" if gain<=max_gain else "FAILED",gain,max_gain,
                  condition=cond,precision="complex128",limitations="Perturbación de b con A fija")

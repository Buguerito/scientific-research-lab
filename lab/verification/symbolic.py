"""Exact, trusted SymPy objects only. Never parse untrusted input."""
import shutil
import subprocess
import sympy as sp

from .reports import result


def identity(lhs, rhs, condition=sp.true):
    if not all(isinstance(v, (int, sp.Basic)) for v in (lhs, rhs)):
        raise TypeError("use expresiones escalares exactas")
    a, b = sp.Integer(lhs) if isinstance(lhs,int) else lhs, sp.Integer(rhs) if isinstance(rhs,int) else rhs
    if condition == sp.false or any(v.has(sp.Float, sp.nan, sp.zoo, sp.oo, -sp.oo)
                                    or v.is_finite is False for v in (a,b)):
        return result("INCONCLUSIVE", None, 0, limitations="Dominio vacío, no finito o aproximado")
    difference = sp.simplify(sp.refine(a-b, condition))
    restrictions = [sp.denom(sp.together(v)) for v in (a,b)]
    status = "INCONCLUSIVE"
    if difference == 0:
        status = "PASSED"
    elif difference.is_number and difference.is_zero is False and difference.is_finite:
        status = "FAILED"
    return result(status, difference, 0, precision="exact", condition=condition,
                  scope="conditional" if condition != sp.true or restrictions != [1,1]
                  or any(len(s.assumptions0)>1 for s in a.free_symbols|b.free_symbols)
                  else "common_domain",
                  denominators=restrictions, limitations="Solo en el dominio común definido bajo los supuestos. "
                  "La simplificación no certifica dominios ni constituye prueba formal.")


def transform(expr, operation, args, expected):
    operations = dict(simplify=sp.simplify, derivative=sp.diff, integral=sp.integrate,
                      limit=sp.limit, series=sp.series, determinant=sp.det,
                      substitute=lambda e, pairs:e.subs(pairs, simultaneous=True))
    value = operations[operation](expr, *args)
    answer = identity(value, expected)
    answer["details"]["transformed"] = value
    return answer


def dimensions(lhs, rhs):
    """Commensurability in SI, not equality of numerical magnitudes."""
    from sympy.physics.units import Quantity
    from sympy.physics.units.systems.si import SI
    if not all(isinstance(e,sp.Basic) and e.has(Quantity) for e in (lhs,rhs)):
        return result("INCONCLUSIVE",None,limitations="Faltan unidades explícitas")
    try:
        ds = SI.get_dimension_system()
        left, right = [SI._collect_factor_and_dimension(e)[1] for e in (lhs,rhs)]
        return result("PASSED" if ds.equivalent_dims(left,right) else "FAILED",
                      left,right,limitations="Solo dimensiones SI. Símbolos sin unidad se tratan como escalares.")
    except (TypeError,ValueError,KeyError):
        return result("INCONCLUSIVE",None,limitations="Revisar suma o dimensión no soportada")


def wolfram_control():
    """Optional local cross-check, fixed expression, no external code input."""
    exe = shutil.which("wolframscript")
    if not exe:
        return result("NOT_RUN", None, "0", limitations="WolframScript ausente")
    try:
        p = subprocess.run([exe, "-local", "-code", "Simplify[Sin[x]^2+Cos[x]^2-1]"],
                           capture_output=True, text=True, timeout=25, errors="replace")
    except (OSError, subprocess.TimeoutExpired) as exc:
        return result("NOT_RUN", None, "0", limitations=str(exc))
    status = "NOT_RUN" if p.returncode else ("PASSED" if p.stdout.strip()=="0" else "INCONCLUSIVE")
    return result(status, p.stdout, "0", stderr=p.stderr, exit_code=p.returncode,
                  limitations="Solo control elemental del kernel local")

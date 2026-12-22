"""Simulación del protocolo, sin invocar LLM ni simular una firma humana."""
import argparse

from lab.examples import run
from lab.store import project, save
from lab.workflow import render, start, state, submit


def delivery(status, **payload):
    base = {k: status[k] for k in ("roles", "stage", "parent")}
    return dict(base, tokens=500, usage="estimated", **payload)


def fixture(status, errors):
    steps = {
        "literature": dict(summary="Cooley y Tukey describen el algoritmo de la FFT.",
                           references=["Cooley y Tukey (1965), DOI 10.1090/S0025-5718-1965-0178586-1."],
                           limitations="Antecedente algorítmico, sin garantía de exactitud para esta EDP."),
        "hypotheses": dict(summary="Error decreciente hasta el redondeo.", hypothesis="Error < 1e-12 con N=32",
                           falsifier="Error mayor o igual a 1e-12."),
        "methods": dict(summary="Semigrupo discreto frente a serie de Fourier–Bessel.",
                        methods=[dict(role=role, approach=method, prediction="Error < 1e-12 en N=32")
                                 for role, method in zip(status["roles"], ["Bessel", "FFT", "Cuadratura"])]),
        "derivation": dict(summary="Cada modo k decae como exp(−k²t). La amplitud inicial es I_k(1).",
                           claims=[]),
        "experiment": dict(summary="Mallas periódicas de 8, 16 y 32 puntos sin extremo duplicado.",
                           command="python -m lab example physics",
                           claims=[dict(kind="numérico", statement="El error máximo cae al refinar estas tres mallas.",
                                        evidence=f"Errores frente a la serie de 40 modos en ../data.json — {errors}")]),
        "counterexamples": dict(summary="N=8 descarta exactitud para toda malla.",
                                attack="Ensayar la malla más gruesa", refuted=False),
        "review": dict(summary="Dictamen de prueba programado, sin revisión científica independiente.",
                       target=status["target"], verdict="accept", objections=[],
                       reproduction="Dos ejecuciones con idéntica huella.",
                       citations="La referencia solo se usa para identificar la FFT."),
        "formal": dict(summary="Resultados de punto flotante.", checks=[],
                       reason="No hay una afirmación de demostración."),
        "publication": dict(summary="Simulación del flujo de trabajo. La disipación suaviza los modos altos.",
                            limitations="Solo un dato inicial, tres mallas y una referencia truncada.",
                            next_question="¿Cómo se modifica la convergencia con regularidad finita?")
    }
    return delivery(status, **steps[status["stage"]])


def verify_fixture(folder,s,errors):
    """One real monotonicity check for the example; tests use a synthetic series."""
    from lab.verification import run as verify
    from lab.verification.numerical import convergence
    if s["stage"]=="counterexamples":
        verify(folder.name,convergence,case_folder=folder,
               claim_id=f"v{s['iteration']}/experiment.json#/claims/0",
               domain="N=8,16,32",assumptions="Errores positivos; paso proporcional a 1/N",
               errors=errors if len(errors) else [4.,2.,1.],steps=[1/8,1/16,1/32],min_order=1e-12)


def demo(folder):
    start(folder, "¿Cómo cambia el error para uₜ = uₓₓ con dato exp(cos x) a t = 0.08?", "quick", "physics")
    a, b = run("physics"), run("physics")
    if not a["result"]["passed"] or a["sha256"] != b["sha256"]:
        raise ValueError("control fallido")
    save(folder / "data.json", a)
    s = state(folder)
    while s["stage"] != "done":
        verify_fixture(folder,s,a["result"]["linf"])
        s = submit(folder, fixture(s, a["result"]["linf"]))
    return render(folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("id", nargs="?", default="demo-calor")
    print(demo(project(parser.parse_args().id)))

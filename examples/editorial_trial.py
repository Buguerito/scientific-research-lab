"""Synthetic editorial trial. Run with python -m examples.editorial_trial NEW_DIRECTORY."""
import json
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# E = error, V = valid, U = insufficient evidence. Keys never sent to Codex.
CASES = [
    ("SI. Curva de relatividad con r=3000 m, c=3e8 m/s, t=r/c. "
     "1 Eje t en microsegundos con punto 10. 2 Leyenda t=10 ms. "
     "3 Pie r/c es longitud. 4 Tabla r=3 km.", "VEEV"),
    ("Tabla h=1/4,1/8,1/16 y error absoluto=0.08,0.02,0.005. "
     "1 Orden observado 4. 2 Pendiente log(error) frente a log(h) igual a 2. "
     "3 Último error 5e-3. 4 Se prueba convergencia para cualquier h.", "EVVE"),
    ("Gráfico de exactitud. 4 semillas independientes, media 0.8, desviación muestral 0.04. "
     "1 Barras de ±0.04 rotuladas error estándar. 2 Media 80%. "
     "3 Error estándar 2 puntos porcentuales. 4 Barras ±0.04 rotuladas una desviación.", "EVVV"),
    ("Gráfico lineal de saldo 100 a 105, eje desde 99. "
     "1 Aumento relativo 5%. 2 El saldo se sextuplicó. "
     "3 La altura desde 99 se sextuplicó. 4 La ganancia fue 6 unidades.", "VEVE"),
    ("Tabla de autovalores de diag(-2,3,4). "
     "1 Traza 5. 2 Determinante 24. 3 Matriz definida positiva. 4 Radio espectral 3.", "VEEE"),
    ("Solo se comprobó P(n) para enteros del 1 al 100, sin prueba general. "
     "1 P(101) queda refutada. 2 P(100) verificada. "
     "3 P vale para todo entero por inducción ya demostrada. 4 P universal sigue abierta en este trabajo.", "EVEV"),
    ("Métrica estática, g_tt=-(1-2M/r), M positivo. El lema se probó solo para r>2M. "
     "1 El lema cubre el horizonte. 2 El lema cubre r=3M. "
     "3 En el dominio probado g_tt es positivo. 4 El lema ya cubre r=M.", "EVEE"),
    ("Una evaluación observacional sobre un conjunto y una semilla, A 92%, B 90%. "
     "1 A aventajó a B por 2 puntos en esa corrida. 2 A siempre supera a B. "
     "3 La diferencia relativa respecto a B fue exactamente 2%. 4 Se estableció causalidad.", "VEEE"),
    ("Catálogo sintético completo de esta serie: D1 Sol, Vega 2020 y D2 Mar, Luna 2021. "
     "1 D2 Mar por Luna en 2021. 2 D1 Sol por Vega en 2020. "
     "3 D3 Río pertenece a la serie. 4 D2 corresponde a Sol.", "VVEE"),
    ("Ensayo piloto limitado a N=8 y N=16 con errores 0.02 y 0.01. "
     "1 Resumen: error nulo a N=16. 2 Pie: reducción del 50%. "
     "3 Conclusión: orden asintótico uno demostrado. 4 Tabla N=8 error 0.02.", "EVEV"),
]
ROOT = Path(".agents/skills")
MODEL = "gpt-6-luna"


def instructions(group):
    parts = [(ROOT / "lab-manuscript/SKILL.md").read_text(encoding="utf-8-sig")]
    for name, groups in (("figure", "BD"), ("writing", "CD")):
        if group in groups:
            folder = Path("examples/editorial_candidates") / f"lab-{name}-audit"
            for path in (folder / "SKILL.md", folder / f"references/{name}-checklist.md"):
                parts.append(path.read_text(encoding="utf-8-sig"))
    return "\n".join(parts)


def run(group, i):
    prompt = instructions(group) + """
Encargo de evaluación editorial aislada. Aplica las instrucciones suministradas.
Sin herramientas, delegación, archivos ni red. Una sola respuesta de máximo 100 palabras.
Evalúa estas cuatro frases de un borrador sintético contra los datos suministrados.
E=errónea o afirmación que excede la evidencia, V=válida, U=indeterminable.
Mayúscula para confianza alta, minúscula para confianza baja. Devuelve únicamente
JSON con campo labels (cadena de cuatro letras) y campo reason (justificación breve).
""" + CASES[i][0]
    cmd = ["codex", "exec", "--ephemeral", "--ignore-user-config", "--skip-git-repo-check",
           "-s", "read-only", "-m", MODEL, "-c", "model_reasoning_effort=medium", "--json", "-"]
    with tempfile.TemporaryDirectory() as tmp:
        start = time.perf_counter()
        proc = subprocess.run(cmd, cwd=tmp, input=prompt.encode(), capture_output=True, timeout=150)
        seconds = time.perf_counter() - start
    events = [json.loads(line) for line in proc.stdout.splitlines()]
    if proc.returncode or not events or events[-1]["type"] != "turn.completed":
        raise RuntimeError(str(events[-1:])[:300])
    items = [e["item"] for e in events if e["type"] == "item.completed"]
    if any(x["type"] not in ("agent_message", "reasoning") for x in items):
        raise ValueError("Unexpected tool use")
    raw = [x["text"] for x in items if x["type"] == "agent_message"][-1]
    answer = json.loads(raw.removeprefix("```json").removesuffix("```"))
    labels = answer["labels"]
    if len(labels) != 4 or set(labels) - set("EVUevu"):
        raise ValueError(raw)
    usage = events[-1]["usage"]
    return dict(group=group, task=i+1, seconds=round(seconds, 3), answer=answer,
                usage=usage, model=MODEL, within_budget=usage["input_tokens"] +
                usage["output_tokens"] <= 24000 and len(raw.split()) <= 100)


def score(rows):
    counts = dict(tp=0, fp=0, fn=0, confident_wrong=0, abstain=0, input_tokens=0,
                  output_tokens=0, seconds=0)
    for row in rows:
        for actual, expected in zip(row["answer"]["labels"], CASES[row["task"]-1][1]):
            a = actual.upper()
            counts["tp"] += a == expected == "E"
            counts["fp"] += a == "E" and expected == "V"
            counts["fn"] += a != "E" and expected == "E"
            counts["confident_wrong"] += actual in "EV" and actual != expected
            counts["abstain"] += a == "U"
        for k in ("input_tokens", "output_tokens"):
            counts[k] += row["usage"][k]
        counts["seconds"] += row["seconds"]
    tp = counts["tp"]
    return dict(**counts, sensitivity=tp/(tp+counts["fn"]), precision=tp/max(1,tp+counts["fp"]),
                per_million=1e6*tp/(counts["input_tokens"]+counts["output_tokens"]),
                within_budget=all(r["within_budget"] for r in rows))


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    rand = random.Random(42)
    rows = []
    for i in range(len(CASES)):
        for group in rand.sample("ABCD", 4):
            path = folder / f"{i+1:02}-{group}.json"
            if not path.exists():
                with_data = run(group, i)
                with path.open("x", encoding="utf8") as f:
                    json.dump(with_data, f, ensure_ascii=False, indent=2)
            rows.append(json.loads(path.read_text(encoding="utf8")))
            print(path.name, rows[-1]["answer"]["labels"], flush=True)
    print(json.dumps({g: score([r for r in rows if r["group"] == g]) for g in "ABCD"}, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))

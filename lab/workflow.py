"""Control del ciclo científico. Codex coordina, este módulo valida las entregas."""
from datetime import datetime, timezone
from pathlib import Path

from . import formal
from .store import STAGES, digest, read, require, save, validate

# presupuesto total, hilos simultáneos, rondas, métodos independientes
MODES = {"quick": (80000, 1, 1, 2), "deep": (220000, 2, 3, 2),
         "frontier": (600000, 3, 5, 3)}
DOMAINS = {"math": "mathematical_researcher", "physics": "theoretical_physicist",
           "finance": "quantitative_researcher", "ai": "ai_researcher"}
PI, COMP = "principal_investigator", "computational_scientist"
FIELDS = {
    "literature": "references (lista de fuentes y localizadores), limitations",
    "hypotheses": "hypothesis, falsifier",
    "methods": "approach, prediction",
    "derivation": "claims (lista, puede estar vacía)",
    "experiment": "claims (lista), command (o justificación de inaplicabilidad)",
    "counterexamples": "attack, refuted (booleano)",
    "review": "target, verdict (accept o revise), objections (lista), reproduction, citations",
    "formal": "reason, checks (lista, vacía si no procede)",
    "publication": "limitations, next_question"
}


def start(folder, question, mode, domain, parent=None):
    require(question.strip() and mode in MODES and domain in DOMAINS, "problema inválido")
    folder.mkdir(parents=True, exist_ok=False)
    save(folder / "problem.json", dict(question=question, mode=mode, domain=domain, parent=parent,
                                       started=datetime.now(timezone.utc).isoformat()))


def plan(p):
    specialist = DOMAINS[p["domain"]]
    return {"literature": ["literature_researcher"], "hypotheses": [PI],
            "methods": [specialist, COMP, "mathematical_researcher" if specialist !=
                        "mathematical_researcher" else "theoretical_physicist"][:MODES[p["mode"]][3]],
            "derivation": [specialist], "experiment": [COMP],
            "counterexamples": ["mathematical_researcher" if specialist !=
                                "mathematical_researcher" else COMP],
            "review": ["adversarial_reviewer"], "formal": ["formal_verifier"],
            "publication": ["scientific_writer"]}


def state(folder):
    p = read(folder / "problem.json")
    limit, concurrency, rounds, _ = MODES[p["mode"]]
    roles = plan(p)
    used, measured = 0, 0
    previous = None
    for n in range(1, rounds + 1):
        base = folder / f"v{n}"
        records = {"problem": p, "previous_review": previous}
        target = None
        for stage in STAGES[1:]:
            if stage == "review":
                target = digest(records)
            path = base / (stage + ".json")
            if not path.exists():
                break
            item = read(path)
            require(item["seal"] == digest({k: v for k, v in item.items() if k != "seal"}),
                    "entrega modificada después de registrarse")
            require(item["parent"] == digest(records), "cadena modificada")
            records[stage] = item
            used += item["tokens"]
            measured += item["tokens"] if item["usage"] == "measured" else 0
            if stage == "review" and item["verdict"] == "revise":
                break
        if "review" in records and records["review"]["verdict"] == "revise":
            previous = digest(records)
            if n < rounds and used < limit:
                continue
            stage = "escalate"
        elif "publication" in records:
            stage = "done"
        elif used >= limit:
            stage = "escalate"
        return dict(stage=stage, iteration=n, roles=roles.get(stage, []),
                    concurrency=concurrency, remaining=limit-used, measured=measured,
                    charged=used, target=target, parent=digest(records), fields=FIELDS.get(stage),
                    records=records)
    raise ValueError("sin rondas")


def claims(records):
    return records["derivation"]["claims"] + records["experiment"]["claims"]


def submit(folder, item):
    s = state(folder)
    stage, r = s["stage"], s["records"]
    require(stage in FIELDS and item["stage"] == stage and item["parent"] == s["parent"],
            "fase no vigente o expediente modificado")
    require(item["roles"] == s["roles"] and item["summary"].strip(), "autor o resumen inválido")
    require(item["usage"] in ("estimated", "measured") and type(item["tokens"]) is int
            and item["tokens"] > 0, "falta consumo medido o estimado")
    overspent = item["tokens"] > s["remaining"]
    metrics = item.get("metrics", {})
    require(isinstance(metrics, dict), "metrics inválido")
    for name, value in metrics.items():
        require(name in ("input_tokens", "output_tokens", "agents", "tool_calls", "seconds",
                         "duplicate_context_bytes", "repeated_tasks") and
                (type(value) is int or (name == "seconds" and type(value) is float))
                and 0 <= value < float("inf"), "métrica inválida")
    if {"input_tokens", "output_tokens"} & metrics.keys():
        require(item["usage"] == "measured" and
                metrics["input_tokens"] + metrics["output_tokens"] == item["tokens"],
                "uso inconsistente")
    if "tests" in item:
        tests = item["tests"]
        require(isinstance(tests, dict) and all(isinstance(tests.get(k), list) and
                all(isinstance(v, str) and v.strip() for v in tests[k])
                for k in ("passed", "failed", "skipped")), "registro de pruebas inválido")
        if stage in ("formal", "publication"):
            require(not tests["failed"], "pruebas fallidas después del dictamen")
    require(all(item.get(k, "").strip() for k in {
        "hypotheses": ["hypothesis", "falsifier"], "experiment": ["command"],
        "literature": ["limitations"], "counterexamples": ["attack"],
        "review": ["reproduction", "citations"], "formal": ["reason"],
        "publication": ["limitations", "next_question"]}.get(stage, [])), "campos vacíos")
    if stage == "literature":
        require(isinstance(item["references"], list), "faltan referencias o []")
    if stage == "methods":
        lanes = item["methods"]
        require([x["role"] for x in lanes] == s["roles"] and
                len({x["approach"].strip().casefold() for x in lanes}) == len(lanes)
                and all(x["prediction"].strip() and x["approach"].strip() for x in lanes),
                "faltan métodos distintos")
    if stage in ("derivation", "experiment"):
        require(isinstance(item["claims"], list), "claims debe ser una lista")
        available = {f"v{s['iteration']}/derivation.json#/claims/{j}"
                     for j in range(len(r.get("derivation", {}).get("claims", [])))}
        for j, c in enumerate(item["claims"]):
            validate(c)
            deps = c.get("depends_on", [])
            require(isinstance(deps, list) and all(x in available for x in deps),
                    "dependencia ausente o futura")
            available.add(f"v{s['iteration']}/{stage}.json#/claims/{j}")
            if c["kind"] in ("conjetura", "abierto"):
                require(c.get("evidence", "").strip(), "indicar fundamento o laguna")
        if stage == "experiment":
            require(item["claims"] or r["derivation"]["claims"], "sin afirmaciones")
    if stage == "counterexamples":
        require(type(item["refuted"]) is bool, "refuted debe ser booleano")
    if stage == "review":
        require(item["target"] == s["target"] and item["verdict"] in ("accept", "revise")
                and isinstance(item["objections"], list), "dictamen no vinculado")
        if item["verdict"] == "accept":
            require(not any(i.get("tests", {}).get("failed") for i in
                            [*r.values(), item] if isinstance(i, dict)), "pruebas fallidas")
            require(not item["objections"] and not r["counterexamples"]["refuted"],
                    "resolver objeciones o revisar")
    if stage == "formal":
        require(isinstance(item["checks"], list), "se necesita lista de controles")
        for ck in item["checks"]:
            validate_check(ck, claims(r))
    if stage == "publication":
        require(not overspent, "presupuesto excedido, detener y escalar")
        for c in claims(r):
            validate(c)
        for ck in r["formal"]["checks"]:
            validate_check(ck, claims(r))
        if any(c["kind"] == "demostrado" for c in claims(r)) or r["formal"]["checks"]:
            approval = read(folder / f"v{s['iteration']}" / "human.json")
            require(approval["parent"] == s["parent"] and approval["reviewer"].strip()
                    and approval["proof_and_translation_checked"] is True, "falta revisión humana")
    require("seal" not in item, "no incluir seal en la entrega")
    save(folder / f"v{s['iteration']}" / (stage + ".json"), dict(item, seal=digest(item)))
    return state(folder)


def validate_check(ck, results):
    folder = Path(ck["folder"])
    require(folder.resolve().is_relative_to(Path("formal").resolve()), "fuera de formal/")
    report = formal.check(folder)
    require(report["sha256"] == ck["sha256"] and any(
        c["kind"] == "demostrado" and c["statement"] == report["original"] for c in results),
        "la formalización no corresponde a una afirmación revisada")
    return report["original"]


def render(folder):
    s = state(folder)
    require(s["stage"] == "done", "todavía no publicable")
    r = s["records"]
    base = folder / f"v{s['iteration']}"
    out = base / "manuscript.md"
    for ck in r["formal"]["checks"]:
        validate_check(ck, claims(r))
    if any(c["kind"] == "demostrado" for c in claims(r)):
        approval = read(base / "human.json")
        require(approval["parent"] == r["publication"]["parent"] and approval["reviewer"].strip()
                and approval["proof_and_translation_checked"] is True, "revisar conformidad")
    lines = ["# " + r["problem"]["question"], r["publication"]["summary"],
             "## Resultados y alcance"]
    for c in claims(r):
        lines.append("**" + c["kind"].capitalize() + "** — " + c["statement"])
        if c["kind"] == "demostrado":
            lines.append(c["proof"])
        if c.get("evidence"):
            lines.append(c["evidence"])
    for stage in STAGES[1:-1]:
        heading = dict(literature="Antecedentes", hypotheses="Hipótesis", methods="Métodos",
                       derivation="Derivación", experiment="Experimento", counterexamples="Intentos de refutación",
                       review="Revisión adversarial", formal="Alcance formal")[stage]
        lines.append(f"## {heading}\n\n" + r[stage]["summary"] + f"\n\n[Registro]({stage}.json)")
    lines.extend(["## Límites", r["publication"]["limitations"], "## Pregunta abierta",
                  r["publication"]["next_question"], "## Referencias"])
    lines.extend("- " + str(x) for x in r["literature"]["references"])
    lines.append("Huella del expediente `" + s["parent"] + "`")
    with out.open("x", encoding="utf-8") as f:
        f.write("\n\n".join(lines) + "\n")
    return str(out)

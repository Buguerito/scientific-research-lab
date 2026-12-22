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


EVIDENCE_TYPES = {"SYMBOLIC", "NUMERICAL", "FORMAL_PROOF", "PROPERTY_BASED_TEST", "REGRESSION_TEST"}


def contract(mode, overrides=None):
    limit, threads, rounds, _ = MODES[mode]
    options = {} if overrides is None else overrides
    defaults = dict(max_attempts=rounds+1, review_budget=limit//5, token_limit=limit,
                    risk="standard" if mode=="quick" else "high",
                    verification_requirements=[], assumptions=[], criteria=[], missing_critical=[])
    require(isinstance(options,dict) and options.keys() <= defaults.keys(),"opción de contrato inválida")
    cfg = defaults | options
    if "review_budget" not in options and type(cfg["token_limit"]) is int:
        cfg["review_budget"] = max(1, cfg["token_limit"] // 5)
    for key in ("token_limit","max_attempts","review_budget"):
        require(type(cfg[key]) is int and cfg[key]>0,"límite inválido")
    require(cfg["max_attempts"]<=rounds+1 and cfg["token_limit"]<=limit
            and cfg["review_budget"]<=cfg["token_limit"] and cfg["risk"] in ("standard","high","critical"),
            "contrato fuera del presupuesto del modo")
    for key in ("verification_requirements","assumptions","criteria","missing_critical"):
        require(isinstance(cfg[key],list) and all(isinstance(x,str) and x.strip() for x in cfg[key]),
                "se requiere lista de textos")
    require(set(cfg["verification_requirements"]) <= EVIDENCE_TYPES,"tipo de evidencia desconocido")
    return dict(cfg, concurrency=threads, max_rounds=rounds, checkpoint="each submission and verification",
                escalation="L0 tools > L1 owner > L2 independent > L3 critical > L4 human",
                verification_policy="numeric/experimental require a bound control; proof requires human.json")


def start(folder, question, mode, domain, parent=None, overrides=None):
    require(question.strip() and mode in MODES and domain in DOMAINS, "problema inválido")
    cfg = contract(mode, overrides)
    folder.mkdir(parents=True, exist_ok=False)
    save(folder / "problem.json", dict(question=question, mode=mode, domain=domain, parent=parent,
                                       contract=cfg, started=datetime.now(timezone.utc).isoformat()))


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
    if "contract" in p:
        limit = p["contract"]["token_limit"]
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
                if stage == "review":
                    from .verification.reports import linked
                    receipts = [row["sha256"] for part in ("derivation","experiment")
                                for i in range(len(records[part]["claims"]))
                                for row in linked(folder,f"v{n}/{part}.json#/claims/{i}")]
                    if receipts:
                        target = digest([target, receipts])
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


def effective(s):
    r = s["records"]
    p = r["problem"]
    cfg = dict(p.get("contract") or contract(p["mode"]))
    criteria = list(cfg["criteria"])
    if "hypotheses" in r:
        criteria.append(r["hypotheses"]["falsifier"])
    return dict(cfg, objective=p["question"], domain=p["domain"], criteria=criteria)


def gate(folder, s):
    """Resolve mandatory checks without executing arbitrary commands in submissions."""
    from .verification.reports import linked, evidence_type
    cfg, r = effective(s), s["records"]
    problems, reports = [], []
    def issue(reason, owner, level="L1", ref=None):
        problems.append(dict(reason=reason, owner=owner, level=level, claim=ref))
    for missing in cfg["missing_critical"]:
        issue(missing,PI,"L4")
    for stage,item in r.items():
        if isinstance(item,dict) and (item.get("tests",{}).get("failed") or
                item.get("critical_issues") or item.get("unjustified_assumptions")):
            issue("resolver pruebas fallidas, incidencias o supuestos",stage)
    alerts=set()
    if folder.resolve().parent == Path("research").resolve():
        from .evidence import graph
        alerts=set(graph(folder.name,"alerts"))
    assessed = []
    for stage in ("derivation","experiment"):
        for i,c in enumerate(r[stage]["claims"]):
            ref=f"v{s['iteration']}/{stage}.json#/claims/{i}"
            owner=r[stage]["roles"][0]
            validate(c)
            pending=c["kind"] in ("conjetura","abierto")
            active={}
            for row in linked(folder,ref):
                typ=row.get("evidence_type") or evidence_type(row["method"])
                if typ not in active or row["status"]!="NOT_APPLICABLE":
                    active[typ]=row
                reports.append({k:row.get(k) for k in ("verification_id","claim_id","method",
                    "evidence_type","attempt","status","domain","assumptions",
                    "limitations","evidence","sha256")})
            required=set(cfg["verification_requirements"]) | set(c.get("verification_requirements",[]))
            if c["kind"]=="numérico":
                required.add("NUMERICAL")
            formal_required = "FORMAL_PROOF" in required or c.get("formal") is True
            required.discard("FORMAL_PROOF")
            if c["kind"]=="experimental" and not any(active[t]["status"]=="PASSED"
                    for t in set(active)&{"NUMERICAL","REGRESSION_TEST","PROPERTY_BASED_TEST"}):
                required.add("NUMERICAL")
            for typ in sorted(required-set(active)):
                issue("falta control "+typ,owner,"L0",ref)
            for typ,row in active.items():
                status=row["status"]
                if any(c.get(k) and c[k]!=row[k] for k in ("domain","assumptions")):
                    issue("alcance distinto del control",owner,"L1",ref)
                if status=="PASSED" or (status=="NOT_APPLICABLE" and typ not in required
                                        and row["limitations"]):
                    continue
                if pending and status=="INCONCLUSIVE" and typ not in required:
                    continue
                exhausted=row.get("attempt",0)>=cfg["max_attempts"]
                fix="evaluar otro método o precisión" if status=="INCONCLUSIVE" else "diagnosticar y corregir"
                level = "L4" if exhausted else "L3" if cfg["risk"]=="critical" and row.get("attempt",0)>1 else "L1"
                issue(f"{status}: {fix} ({row['evidence']})",owner,level,ref)
            if ref in alerts and not pending:
                issue("alerta científica en el grafo",owner,"L1",ref)
            if c.get("critical_issues") or c.get("unjustified_assumptions"):
                issue("resolver incidencias de la afirmación",owner,"L1",ref)
            if c["kind"]=="demostrado" and formal_required:
                assessed.append(c["statement"])
    if r["counterexamples"]["refuted"] and not all(
            c["kind"] in ("abierto","conjetura") for c in claims(r)):
        issue("refutación pendiente: reformular como resultado abierto o corregir",PI)
    if r.get("review",{}).get("gate",{}).get("report_hash",digest(reports))!=digest(reports):
        issue("cambió la evidencia tras la revisión",PI,"L4")
    if assessed or "FORMAL_PROOF" in cfg["verification_requirements"]:
        sources = ["formal"] if "formal" in r else ["derivation","experiment"]
        checked={validate_check(ck,claims(r)) for part in sources for ck in r[part].get("checks",[])}
        if not assessed or not set(assessed)<=checked:
            issue("falta prueba Lean correspondiente","formal_verifier","L3")
    return dict(contract=cfg,reports=reports,feedback=problems,
                status="BLOCKED" if problems else "READY_FOR_REVIEW",
                outcome="INCONCLUSIVE" if all(c["kind"] in ("abierto","conjetura")
                                              for c in claims(r)) else "REVIEW_REQUIRED")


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
            extra=c.get("verification_requirements",[])
            require(isinstance(extra,list) and all(isinstance(x,str) and x in EVIDENCE_TYPES
                    for x in extra),"control de afirmación desconocido")
            require(c["kind"]=="demostrado" or not ("FORMAL_PROOF" in extra or c.get("formal") is True),
                    "la prueba formal requiere una afirmación demostrada")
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
        cfg=effective(s)
        require(item["tokens"]<=min(cfg["review_budget"],s["remaining"]),"saldo de revisión agotado")
        require(item["target"] == s["target"] and item["verdict"] in ("accept", "revise")
                and isinstance(item["objections"], list), "dictamen no vinculado")
        if item["verdict"] == "accept":
            check=gate(folder,s)
            require(not check["feedback"],str(check["feedback"]))
            assessment=item.get("assessment",{})
            require(isinstance(assessment,dict) and not any(a.get(k) for a in (assessment,item)
                    for k in ("critical_issues","unjustified_assumptions")),
                    "incidencias científicas pendientes")
            item=dict(item,gate=dict(contract=cfg,report_hash=digest(check["reports"]),
                                     outcome=check["outcome"]))
            require(not any(i.get("tests", {}).get("failed") for i in
                            [*r.values(), item] if isinstance(i, dict)), "pruebas fallidas")
            require(not item["objections"],
                    "resolver objeciones o revisar")
    if stage == "formal":
        require(isinstance(item["checks"], list), "se necesita lista de controles")
        candidate=dict(s,records=dict(r,formal=item))
        require(not gate(folder,candidate)["feedback"],"controles pendientes tras revisión")
        for ck in item["checks"]:
            validate_check(ck, claims(r))
    if stage == "publication":
        check=gate(folder,s)
        require(not check["feedback"] and not item.get("critical_issues")
                and not item.get("unjustified_assumptions"),"aceptación bloqueada")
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
    if "gate" in r["review"]:
        require(not gate(folder,s)["feedback"],"revisar evidencia antes de publicar")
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

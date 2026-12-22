"""Coordinator-only policy and projections of the sealed journal."""
from .store import STAGES, read, require
from .workflow import MODES, claims, plan, validate_check, effective, gate

# Scientific inputs, in addition to the question and any correction.
INPUTS = {
    "literature": (),
    "hypotheses": ("literature",),
    "methods": ("hypotheses",),
    "derivation": ("hypotheses", "methods", "literature"),
    "experiment": ("hypotheses", "methods", "derivation"),
    "counterexamples": ("hypotheses", "derivation", "experiment"),
    "review": STAGES[1:7],
    "formal": ("derivation", "experiment"),
    "publication": STAGES[1:-1],
}
META = {"tokens", "usage", "roles", "parent", "stage", "seal", "metrics", "target"}


def tool_policy(stage):
    """Give the coordinator one short hint, not a tool catalog."""
    return {"experiment": "numerical/deterministic; compact for long diagnostics",
            "methods": "native or symbolic; compact for large code fragments",
            "derivation": "symbolic/deterministic",
            "review": "original evidence required; compact for triage only",
            "formal": "lean"}.get(stage, "native")


def journal(folder, s):
    for n in range(1, s["iteration"]):
        for key in STAGES[1:8]:
            yield n, read(folder / f"v{n}" / (key + ".json"))
    for key in STAGES[1:]:
        if key in s["records"]:
            yield s["iteration"], s["records"][key]


def recommend(folder, s):
    key, r = s["stage"], s["records"]
    if key not in INPUTS:
        return dict(stop=key, batch=0)
    p = r["problem"]
    roles = plan(p)
    pending = STAGES[STAGES.index(key):]
    complex_task = key in ("methods", "derivation", "experiment", "review", "formal")
    uncertain = s["iteration"] > 1 or key in ("literature", "hypotheses") or any(
        c["kind"] in ("abierto", "conjetura") for k in ("derivation", "experiment")
        for c in r.get(k, {}).get("claims", []))
    critical = key in ("hypotheses", "review", "formal", "publication", "derivation")
    cap = s["remaining"] // sum(len(roles[k]) for k in pending)
    cfg=effective(s)
    critical = critical or cfg["risk"]=="critical"
    unit = cfg["token_limit"] // sum(map(len, roles.values()))
    cost = unit * len(s["roles"])
    repeated = False
    if s["iteration"] > 1:
        prior = [i for _, i in journal(folder, s) if i["stage"] == key]
        if prior:
            cost = prior[-1]["tokens"]
        if key == "literature" and s["iteration"] > 2:
            reviews = [i for _, i in journal(folder, s) if i["stage"] == "review"]
            repeated = bool(reviews[-1]["objections"]) and (
                reviews[-1]["objections"] == reviews[-2]["objections"])
    stop = "reassess_progress" if repeated else (
        "budget" if not cap or cost > s["remaining"] else None)
    parallel = key == "methods" and cost <= cap * len(s["roles"])
    level="L1"
    feedback=[]
    if cfg["missing_critical"]:
        stop,level="critical_information","L4"
    if key=="review":
        cap=min(cap,cfg["review_budget"])
        feedback=gate(folder,s)["feedback"]
        level="L2"
        if feedback:
            level=max(x["level"] for x in feedback)
            stop="verification"
    if key=="formal":
        level="L3" if any(c["kind"]=="demostrado" for c in claims(r)) else "L0"
    return dict(contract=cfg,level=level,feedback=feedback,
                tools=tool_policy(key), complexity="high" if complex_task else "medium",
                uncertainty="high" if uncertain else "medium",
                importance="high" if critical else "medium",
                effort="high" if critical and (complex_task or uncertain) else "medium",
                estimated_phase_tokens=cost, target_per_thread=cap, stop=stop,
                batch=0 if stop else min(s["concurrency"], len(s["roles"])) if parallel else 1)


def route(folder, s, role):
    require(role in s["roles"], "rol fuera de fase")
    policy = recommend(folder, s)
    require(not policy["stop"], "detener y reevaluar")
    key, r = s["stage"], s["records"]
    if key=="review":
        # Never forward entire deliveries, authors, model votes or private extensions.
        data={"contract":policy["contract"],"handoff":{},
              "reports":gate(folder,s)["reports"]}
        for stage,fields in {
            "literature":("references","limitations"),"hypotheses":("hypothesis","falsifier"),
            "counterexamples":("attack",),"experiment":("command",),
            "derivation":()}.items():
            item=r[stage]
            handoff={k:item[k] for k in fields if isinstance(item[k],str)}
            if stage=="literature":
                handoff["references"]=[ref if isinstance(ref,str) else
                    {k:v for k,v in ref.items() if k in ("doi","title","year","url","locator","author")
                     and isinstance(v,(str,int))} for ref in item["references"] if isinstance(ref,(str,dict))]
            if stage in ("derivation","experiment"):
                handoff["claims"]=[{k:v for k,v in c.items() if k in
                    ("statement","kind","evidence","proof","domain","assumptions","depends_on",
                     "verification_requirements")
                    and (isinstance(v,str) or (isinstance(v,list) and all(isinstance(x,str) for x in v)))}
                    for c in item["claims"]]
            data["handoff"][stage]=handoff
        data["handoff"]["methods"]=[m["approach"] for m in r["methods"]["methods"]]
        data["review_scope"]=["physical assumptions","mathematical interpretation",
                              "scientific consistency","references","reproduction","limitations",
                              "originality if applicable","clarity"]
    else:
        data = {k: {a: b for a, b in r[k].items() if a not in META} for k in INPUTS[key]}
    if s["iteration"] > 1 and key != "review":
        prev = read(folder / f"v{s['iteration']-1}" / "review.json")
        data["correction"] = prev["objections"] or prev["summary"]
    packet = dict(stage=key, role=role, parent=s["parent"], question=r["problem"]["question"],
                  fields=s["fields"], context=data, budget=policy["target_per_thread"])
    if key == "review":
        packet["target"] = s["target"]
        packet["fresh_thread"] = True
    if role in ("computational_scientist", "ai_researcher", "adversarial_reviewer"):
        packet["tools"] = policy["tools"]
    return packet


def memory(folder, s, *, with_graph=True):
    from pathlib import Path
    if with_graph and folder.resolve().parent == Path("research").resolve():
        from .evidence import graph
        return graph(folder.name,"memory")
    rows = list(journal(folder, s))
    if s["stage"]=="done" and (s["records"]["formal"]["checks"] or
                               any(c["kind"]=="demostrado" for c in claims(s["records"]))):
        approval = read(folder / f"v{s['iteration']}" / "human.json")
        require(approval["parent"]==s["records"]["publication"]["parent"]
                and approval["reviewer"].strip() and approval["proof_and_translation_checked"] is True,
                "revisar conformidad humana")
    totals = {}
    for name in ("input_tokens", "output_tokens", "agents", "tool_calls", "seconds",
                 "duplicate_context_bytes", "repeated_tasks"):
        values = [i.get("metrics", {}).get(name) for _, i in rows]
        totals[name] = sum(values) if values and None not in values else None
    results = {}
    for n, item in rows:
        for j, c in enumerate(item.get("claims", []) if item["stage"] in
                              ("experiment", "derivation") else []):
            ref = f"v{n}/{item['stage']}.json#/claims/{j}"
            accepted = (s["stage"] == "done" and n == s["iteration"]
                        and c["kind"] not in ("abierto", "conjetura")
                        and all(results[d]["accepted"] for d in c.get("depends_on", [])))
            results[ref] = dict(kind=c["kind"], statement=c["statement"], accepted=accepted,
                                depends_on=c.get("depends_on", []))
    count = sum(x["accepted"] for x in results.values())
    totals["accepted_claims"] = count
    totals["verified_formal_statements"] = None
    if s["stage"] == "done" and s["records"]["formal"]["checks"]:
        checked = {validate_check(ck, claims(s["records"]))
                   for ck in s["records"]["formal"]["checks"]}
        totals["verified_formal_statements"] = len(checked)
        for value in results.values():
            value["formal_match"] = (value["accepted"] and value["kind"] == "demostrado"
                                     and value["statement"] in checked)
    totals["tokens_per_accepted"] = (s["charged"] / count if count and
                                    all(i["usage"] == "measured" for _, i in rows) else None)
    return dict(parent=s["parent"], stage=s["stage"], iteration=s["iteration"],
                results=results, metrics=totals,
                phases=[dict(path=f"v{n}/{i['stage']}.json", summary=i["summary"],
                             tests=i.get("tests")) for n, i in rows])


def recall(folder, s, ref):
    entry = memory(folder, s)["results"].get(ref)
    require(entry and entry["accepted"], "resultado no aceptado o inexistente")
    require(not entry.get("review_required"),"resultado pendiente de revisión")
    path, index = ref.split("#/claims/")
    return dict(parent=s["parent"], ref=ref, claim=read(folder / path)["claims"][int(index)],
                formal_match=entry.get("formal_match", False))


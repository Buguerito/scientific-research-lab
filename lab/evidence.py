"""Per-project evidence projection. Sealed records, reports and append-only notes own the data."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3

from .adaptive import journal
from .store import digest, project, read, require, save, validate
from .workflow import state, effective

TYPES = set("assumption definition dataset model hypothesis counterexample decision limitation "
            "open_problem reference derivation experiment note".split())
RELATIONS = set("DEPENDS_ON DERIVED_FROM ASSUMES SUPPORTS CONTRADICTS REFUTES CITES "
                "USES_DATASET REPRODUCES GENERALIZES EXTENDS EQUIVALENT_TO SUPERSEDES RELATED_TO".split())
# One database per project. Foreign keys cannot silently cross project boundaries.
DDL = """
CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, parent TEXT NOT NULL, revision TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entities(
 id TEXT PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
 type TEXT NOT NULL, body TEXT NOT NULL, source TEXT NOT NULL, hash TEXT NOT NULL,
 metadata TEXT NOT NULL CHECK(json_valid(metadata)));
CREATE INDEX IF NOT EXISTS by_type ON entities(type);
CREATE TABLE IF NOT EXISTS relationships(
 src TEXT REFERENCES entities(id) ON DELETE CASCADE, kind TEXT NOT NULL,
 dst TEXT REFERENCES entities(id) ON DELETE CASCADE, PRIMARY KEY(src,kind,dst), CHECK(src<>dst));
CREATE INDEX IF NOT EXISTS incoming ON relationships(dst,kind);
CREATE VIRTUAL TABLE IF NOT EXISTS words USING fts5(id UNINDEXED,body);
CREATE TABLE IF NOT EXISTS verification_runs(
 id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
 signature TEXT NOT NULL, status TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS equivalent ON verification_runs(signature);
PRAGMA user_version=1;
"""
IMPACT = """
WITH RECURSIVE affected(id) AS (
 SELECT ? UNION
 SELECT CASE WHEN src=id THEN dst ELSE src END FROM relationships JOIN affected
 ON (dst=id AND kind IN ('DEPENDS_ON','DERIVED_FROM','ASSUMES','USES_DATASET','VERIFIED_BY'))
 OR (src=id AND kind IN ('SUPPORTS','REFUTES','CONTRADICTS','SUPERSEDES'))
) SELECT id FROM affected WHERE id<>? ORDER BY id
"""


def sha(path):
    require(path.resolve() == Path.cwd()/path, "ruta redirigida")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def report_signature(r):
    return digest({k:r[k] for k in ("method","inputs","domain","assumptions","code_version",
                                     "dependencies","python","platform","precision","tolerances")})


def collect(folder, s, extra=None):
    nodes, edges, runs = {}, set(), {}
    def node(key, typ, body, source, **meta):
        require(key not in nodes and isinstance(body,str) and body.strip(), "entidad duplicada o vacía")
        nodes[key] = dict(type=typ, body=body, source=source.as_posix(), hash=sha(source), metadata=meta)

    def link(a,k,b):
        require(a!=b and a in nodes and b in nodes, "relación sin extremos válidos")
        edges.add((a,k,b))

    p = s["records"]["problem"]
    node("question","question",p["question"],folder/"problem.json",domain=p["domain"],
         parent=p.get("parent"),contract=effective(s))
    for n,item in journal(folder,s):
        stage = item["stage"]
        key = f"v{n}/{stage}.json"
        path = folder/key
        typ = dict(hypotheses="hypothesis",counterexamples="counterexample",
                   review="decision").get(stage,stage)
        node(key,typ,item.get("hypothesis") or item["summary"],path,iteration=n,
             **{k:item[k] for k in ("falsifier","command","attack","refuted","verdict",
                                     "tests","objections","assessment","gate") if k in item})
        link(key,"RELATED_TO","question")
        if stage=="literature":
            for j,ref in enumerate(item["references"]):
                name = key+f"#/references/{j}"
                node(name,"reference",json.dumps(ref,ensure_ascii=False,sort_keys=True),path)
                link(key,"CITES",name)
        if stage in ("derivation","experiment"):
            for j,c in enumerate(item["claims"]):
                validate(c)
                name = key+f"#/claims/{j}"
                node(name,"claim",c["statement"],path,kind=c["kind"],iteration=n,
                     domain=c.get("domain",p["domain"]), assumptions=c.get("assumptions"),
                     scope="documented" if c.get("domain") else "unspecified")
                link(name,"DERIVED_FROM",key)
                for dep in c.get("depends_on",[]):
                    link(name,"DEPENDS_ON",dep)
                for field in ("proof","evidence"):
                    if c.get(field):
                        node(name+"/"+field,field,c[field],path)
                        link(name+"/"+field,"SUPPORTS",name)
        for field,kind in (("limitations","limitation"),("next_question","open_problem")):
            if item.get(field):
                node(key+"#/"+field,kind,item[field],path)
                link(key+"#/"+field,"RELATED_TO",key)

    reports = project(folder.name,Path(".lab/verification"))
    for path in sorted(reports.glob("*.json")):
        h = sha(path)
        receipt = path.with_suffix(".sha256")
        if receipt.exists():
            require(receipt.read_text().strip()==h,"informe modificado")
        r = read(path)
        require(isinstance(r,dict) and r.get("project_id")==folder.name
                and re.fullmatch("[0-9a-f]{32}",path.stem)
                and r.get("verification_id")==path.stem and r.get("status") in
                ("PASSED","FAILED","INCONCLUSIVE","NOT_APPLICABLE","NOT_RUN"),
                "informe inválido o de otro proyecto")
        uid = "run/"+path.stem
        target = r.get("claim_id")
        bound = bool(target and target in nodes and nodes[target]["type"]=="claim"
                     and receipt.exists() and r.get("claim_hash")==nodes[target]["hash"])
        sig = report_signature(r)
        node(uid,"verification",r["method"],path,status=r["status"],domain=r["domain"],
             assumptions=r["assumptions"],signature=sig,claim_id=target,bound=bound,
             evidence_type=r.get("evidence_type"),attempt=r.get("attempt"),
             previous=r.get("previous"),change=r.get("change"),decision=r.get("decision"),
             owner=r.get("owner"),max_attempts=r.get("max_attempts"))
        runs[uid] = (sig,r["status"])
        if bound:
            link(target,"VERIFIED_BY",uid)

    for uid in runs:
        previous=nodes[uid]["metadata"]["previous"]
        if previous:
            earlier="run/"+previous
            require(earlier in runs,"falta intento anterior")
            link(uid,"RELATED_TO",earlier)
            if nodes[uid]["metadata"]["bound"] and runs[uid][1]!="NOT_APPLICABLE":
                nodes[earlier]["metadata"]["superseded_by"]=uid
    batches = []
    for path in sorted((folder/"graph").glob("*.json")):
        data = read(path)
        require(path.stem==digest(data),"anotación modificada")
        batches.append((data,path))
    if extra:
        batches.append(extra)
    for data,path in batches:
        require(isinstance(data,dict) and set(data)<= {"entities","relationships"} and
                (data.get("entities") or data.get("relationships")), "anotación inválida")
        for x in data.get("entities",[]):
            require(set(x)=={"id","type","body"} and x["type"] in TYPES and
                    re.fullmatch("[a-z][a-z0-9_-]{0,63}",x["id"]),"metadatos de entidad inválidos")
            node("note/"+x["id"],x["type"],x["body"],path)
    for data,path in batches:
        for rel in data.get("relationships",[]):
            require(isinstance(rel,list) and len(rel)==3 and rel[1] in RELATIONS,"relación inválida")
            a,k,b = rel
            link(a,k,b)
            if k=="ASSUMES":
                require(nodes[b]["type"]=="assumption","ASSUMES requiere supuesto")
            if k in ("CITES","USES_DATASET"):
                require(nodes[b]["type"]==("reference" if k=="CITES" else "dataset"),"destino incorrecto")
    # Logical dependence and revision chains are acyclic. Thematic links may loop.
    from graphlib import TopologicalSorter, CycleError
    order = TopologicalSorter()
    for a,k,b in edges:
        if k in ("DEPENDS_ON","DERIVED_FROM","ASSUMES","SUPERSEDES"):
            order.add(a,b)
    try:
        order.prepare()
    except CycleError as exc:
        raise ValueError("ciclo lógico o de revisiones") from exc
    return nodes, sorted(edges), runs


def impact(db,key):
    return [r[0] for r in db.execute(IMPACT,(key,key))]


def annotate(db,nodes,edges,s,formal):
    """Separate reported evidence from claim kind. Never infer proof from a verdict."""
    flags = set()
    for a,k,b in edges:
        if k in ("CONTRADICTS","REFUTES","SUPERSEDES"):
            flags.update([b,*impact(db,b)])
        if (k=="VERIFIED_BY" and nodes[b]["metadata"]["status"] in ("FAILED","INCONCLUSIVE","NOT_RUN")
                and not nodes[b]["metadata"].get("superseded_by")):
            flags.update([a,*impact(db,a)])
    for key,x in nodes.items():
        meta = x["metadata"]
        meta["review_required"] = key in flags
        if x["type"]!="claim":
            continue
        kind = meta["kind"]
        current = meta["iteration"]==s["iteration"]
        checks = [nodes[b]["metadata"]["status"] for a,k,b in edges if a==key and k=="VERIFIED_BY"
                  and not nodes[b]["metadata"].get("superseded_by")]
        meta["signals"] = sorted({k for a,k,b in edges if b==key and k in
                                  ("CONTRADICTS","REFUTES","SUPERSEDES","SUPPORTS")})
        meta["controls"] = checks
        meta["historical"] = not current
        meta["pending"] = (not current or not meta.get("accepted") or key in flags)
        meta["status"] = {"conjetura":"CONJECTURE","abierto":"OPEN","demostrado":"DERIVED",
                          "numérico":"PARTIALLY_SUPPORTED","experimental":"PARTIALLY_SUPPORTED"}[kind]
        if kind=="demostrado" and not meta["pending"] and key in formal:
            meta["status"] = "FORMALLY_PROVEN"
        if (kind=="numérico" and not meta["pending"] and checks and set(checks)=={"PASSED"}
                and meta["scope"]=="documented" and meta["assumptions"]
                and all(nodes[b]["metadata"]["domain"]==meta["domain"]
                        and nodes[b]["metadata"]["assumptions"]==meta["assumptions"]
                        and nodes[b]["body"].startswith(("lab.verification.numerical.",
                                                         "lab.verification.spectral."))
                        for a,k,b in edges if a==key and k=="VERIFIED_BY")):
            meta["status"] = "NUMERICALLY_VERIFIED"
        if key in flags:
            meta["assessment"] = "INCONCLUSIVE"


def refresh(db,folder,s,extra=None,projection=None):
    nodes,edges,runs = collect(folder,s,extra)
    formal = set()
    if s["stage"]=="done":
        from .adaptive import memory
        if projection is None:
            projection = memory(folder,s,with_graph=False)
        for ref,claim in projection["results"].items():
            nodes[ref]["metadata"]["accepted"] = claim["accepted"]
            if claim.get("formal_match") and sum(
                    v["statement"]==claim["statement"] and v["kind"]=="demostrado"
                    for v in projection["results"].values())==1:
                formal.add(ref)
    # Keep the original pins even when an annotation is appended.
    old = dict(db.execute("SELECT id,hash FROM entities"))
    require(all(k in nodes and nodes[k]["hash"]==h for k,h in old.items()),
            "fuente histórica perdida o modificada")
    revision = digest([s["parent"],nodes,edges,sorted(formal)])
    previous = db.execute("SELECT revision FROM projects WHERE id=?",(folder.name,)).fetchone()
    if not previous or previous[0]!=revision:
        db.execute("DELETE FROM words")
        db.execute("DELETE FROM projects WHERE id=?",(folder.name,))
        db.execute("INSERT INTO projects VALUES(?,?,?)",(folder.name,s["parent"],revision))
        db.executemany("INSERT INTO entities VALUES(?,?,?,?,?,?,?)",
                       [(key,folder.name,x["type"],x["body"],x["source"],x["hash"],"{}")
                        for key,x in nodes.items()])
        db.executemany("INSERT INTO relationships VALUES(?,?,?)",edges)
        db.executemany("INSERT INTO verification_runs VALUES(?,?,?)",
                       [(key,*r) for key,r in runs.items()])
        db.executemany("INSERT INTO words VALUES(?,?)",[(key,x["body"]) for key,x in nodes.items()])
    annotate(db,nodes,edges,s,formal)
    if not previous or previous[0]!=revision:
        db.executemany("UPDATE entities SET metadata=? WHERE id=?",
                       [(json.dumps(x["metadata"],ensure_ascii=False,sort_keys=True),k)
                        for k,x in nodes.items()])
    return nodes, edges, revision


def export(folder,nodes,edges,revision):
    root = folder/"exports"/revision
    require(root.resolve()==Path.cwd()/root,"destino redirigido")
    root.mkdir(exist_ok=True,parents=True)
    lines = ["# "+folder.name, "Revisión `"+revision+"`"]
    for key,x in sorted(nodes.items()):
        lines.extend(["## "+key+" · "+x["type"], x["body"],
                      "Origen `"+x["source"]+"` · SHA-256 `"+x["hash"]+"`",
                      "```json\n"+json.dumps(x["metadata"],sort_keys=True,ensure_ascii=False)+"\n```"])
        lines.extend(f"- {k} → `{b}`" for a,k,b in edges if a==key)
    payload = dict(schema=1,revision=revision,project=folder.name,entities=nodes,relationships=edges)
    hashes = {}
    for name,text in (("graph.md","\n\n".join(lines)),("graph.json",json.dumps(
            payload,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False))):
        path = root/name
        content = (text+"\n").encode()
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(content)
        hashes[name] = sha(path)
        require(hashes[name]==hashlib.sha256(content).hexdigest(),"exportación modificada")
    return dict(path=root.as_posix(),sha256=hashes)


def query(db,folder,action,value,nodes,edges,revision,offset):
    def page(keys):
        return [dict(id=k,type=nodes[k]["type"],summary=nodes[k]["body"][:180],
                     review_required=nodes[k]["metadata"]["review_required"])
                for k in keys[offset:offset+5]]
    if action in ("sync","add"):
        return dict(project=folder.name,revision=revision,entities=len(nodes),relationships=len(edges))
    if action=="alerts":
        return [k for k,x in nodes.items() if x["metadata"]["review_required"]]
    if action=="export":
        return export(folder,nodes,edges,revision)
    if action=="pending":
        return page(sorted(k for k,x in nodes.items() if x["metadata"].get("pending")
                           or x["metadata"]["review_required"]))
    require(isinstance(value,str) and value.strip(),"falta identificador o consulta")
    if action=="search":
        literal = '"'+value.replace('"','""')+'"'
        keys = db.execute("SELECT id FROM words WHERE words MATCH ? ORDER BY rank,id LIMIT 5 OFFSET ?",
                          (literal,offset))
        return [dict(id=k,type=nodes[k]["type"],summary=nodes[k]["body"][:180]) for k, in keys]
    if action=="equivalent":
        sig = nodes.get(value,{}).get("metadata",{}).get("signature",value)
        require(re.fullmatch("[a-f0-9]{64}",sig),"indicar firma o ID de ejecución")
        return [dict(id=k,status=status) for k,status in db.execute(
            "SELECT id,status FROM verification_runs WHERE signature=? ORDER BY id LIMIT 5 OFFSET ?",
            (sig,offset))]
    require(value in nodes,"entidad inexistente")
    if action=="show":
        return dict(id=value,**nodes[value])
    if action=="impact":
        return page(impact(db,value))
    if action=="links":
        return [dict(source=a,relation=k,target=b) for a,k,b in db.execute(
            "SELECT src,kind,dst FROM relationships WHERE src=? OR dst=? ORDER BY src,kind,dst LIMIT 5 OFFSET ?",
            (value,value,offset))]
    raise ValueError("operación desconocida")


def graph(project_id,action="sync",value=None,offset=0):
    folder = project(project_id)
    require(offset>=0 and folder.resolve()==Path.cwd()/folder,"proyecto u offset inválido")
    root = project(project_id,Path(".lab/graphs"))
    path = root/"evidence.sqlite"
    require(path.resolve()==Path.cwd()/path,"base redirigida")
    root.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(path,timeout=15)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        require(version in (0,1),"versión de índice no soportada")
        if version==0:
            db.executescript("BEGIN IMMEDIATE;"+DDL+"COMMIT;")
        db.execute("BEGIN IMMEDIATE")
        s = state(folder)
        if action=="add":
            require(isinstance(value,dict),"se requiere un objeto de anotación")
            target = folder/"graph"/(digest(value)+".json")
            require(target.resolve()==Path.cwd()/target,"anotación redirigida")
            if not target.exists():
                temp = target.with_suffix(".pending")
                save(temp,value)
                try:
                    collect(folder,s,(value,temp))
                    refresh(db,folder,s)
                    temp.rename(target)
                finally:
                    temp.unlink(missing_ok=True)
        if action=="memory":
            from .adaptive import memory
            view = memory(folder,s,with_graph=False)
            nodes,_,revision = refresh(db,folder,s,projection=view)
            view["graph_revision"] = revision
            for ref,entry in view["results"].items():
                meta = nodes[ref]["metadata"]
                entry.update(review_required=meta["review_required"], status=meta["status"],
                             reusable=entry["accepted"] and not meta["review_required"])
            return view
        nodes,edges,revision = refresh(db,folder,s)
        return query(db,folder,action,value,nodes,edges,revision,offset)

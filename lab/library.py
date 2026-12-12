"""Índice FTS5 local y resolución explícita de metadatos bibliográficos."""
from contextlib import closing
import html
import json
import os
import re
import sqlite3
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from .store import require, read, save

REV = "0a7d702ba75db81ba09de7600adeefcd637588c1"
SNAPSHOT = Path("library/math.json")
DB = Path(".lab/library.sqlite")
BASE = f"https://github.com/openai/math/blob/{REV}/"


def snapshot(repo, target=SNAPSHOT):
    def show(name):
        return subprocess.check_output(["git", "-C", str(repo), "show", f"{REV}:{name}"],
                                       encoding="utf-8")
    contents = show("CONTENTS.md")
    catalog = set(re.findall(r"id: \.\./(preprints/.+?\.pdf)", show("lean/formalization.yaml")))
    family, rows = None, []
    for line in contents.splitlines():
        header = re.search(r"\*\*(\d{3})\.", line)
        if header:
            family = header[1]
        match = re.search(r"\[(.+?)\]\((preprints/.+?\.pdf)\)", line)
        if match:
            rows.append([family, html.unescape(match[1]), match[2], match[2] in catalog])
    require(len(rows) == 748 and len({r[2] for r in rows}) == 748, f"revisar catálogo {len(rows)}")
    save(target, {"revision": REV, "papers": rows})


def search(query, limit=5, db=DB):
    require(1 <= limit <= 20, "límite entre 1 y 20")
    terms = re.findall(r"\w+", query)
    require(terms, "consulta vacía")
    db.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(db)) as cx, cx:
        cx.execute("CREATE VIRTUAL TABLE IF NOT EXISTS papers USING fts5(family,title,url UNINDEXED,catalog UNINDEXED)")
        if cx.execute("SELECT count(*) FROM papers").fetchone()[0] == 0:
            snap = read(SNAPSHOT)
            require(snap["revision"] == REV, "reconstruir índice")
            cx.executemany("INSERT INTO papers VALUES(?,?,?,?)",
                           ((f, t, BASE + path, c) for f, t, path, c in snap["papers"]))
        cx.row_factory = sqlite3.Row
        expr = " AND ".join('"' + term + '"*' for term in terms)
        return [dict(row) for row in cx.execute(
            "SELECT * FROM papers WHERE papers MATCH ? ORDER BY rank LIMIT ?", (expr, limit))]


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "ScientificResearchLab/1.0"}), timeout=20) as r:
        return r.read(4_000_000)


def lookup(source, query):
    if source == "arxiv":
        params = urlencode({"search_query": "all:" + query, "max_results": 5})
        root = ET.fromstring(fetch("https://export.arxiv.org/api/query?" + params))
        return [{"title": " ".join(e.findtext("{*}title").split()), "id": e.findtext("{*}id"),
                 "year": e.findtext("{*}published")[:4]} for e in root.findall("{*}entry")]
    if source == "openalex":
        params = {"search": query, "per_page": 5}
        if os.getenv("OPENALEX_API_KEY"):
            params["api_key"] = os.environ["OPENALEX_API_KEY"]
        rows = json.loads(fetch("https://api.openalex.org/works?" + urlencode(params)))["results"]
        return [{"title": r["title"], "id": r["id"], "doi": r.get("doi"),
                 "year": r["publication_year"]} for r in rows]
    params = urlencode({"query.bibliographic": query, "rows": 5})
    rows = json.loads(fetch("https://api.crossref.org/works?" + params))["message"]["items"]
    return [metadata(r) for r in rows]


def metadata(r):
    return {"title": (r.get("title") or [""])[0], "doi": r["DOI"].lower(),
            "year": r.get("published", {}).get("date-parts", [[None]])[0][0],
            "author": (r.get("author") or [{}])[0].get("family", "")}


def normalize(t):
    return "".join(ch for ch in html.unescape(t).casefold() if ch.isalnum())


def verify(ref, resolve=fetch):
    doi = ref["doi"].lower()
    if not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
        return "invalid"
    try:
        data = json.loads(resolve("https://api.crossref.org/works/" + quote(doi, safe="/")))
        record = metadata(data["message"])
    except HTTPError as e:
        return "not_found" if e.code == 404 else "unknown"
    except (URLError, OSError, ValueError, KeyError, IndexError, TypeError):
        return "unknown"
    if not all(record.values()):
        return "unknown"
    return "match" if (record["doi"] == doi and record["year"] == ref["year"] and
                       all(normalize(ref[k]) == normalize(record[k])
                           for k in ("title", "author"))) else "mismatch"

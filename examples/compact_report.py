"""Offline paired audit. Keep the original protocol grade alongside semantic grading."""
import hashlib
import json
from pathlib import Path
import sys

from lab.store import read, require, save


def answer_ok(task, answer, expected):
    value = answer.strip().removesuffix(".").strip("`").strip().replace("−", "-").replace(" ", "")
    if task == 1:
        try:
            return list(map(float, value.split(","))) == list(map(float, expected.split(",")))
        except ValueError:
            return False
    return value.lower().replace("í", "i") == expected.lower()


def report(folder):
    cases = read(folder/"cases.json")
    require(len(cases) == 6, "missing cases")
    rows = []
    for task, (raw, op, key, question, expected) in enumerate(cases, 1):
        for group in "AB":
            r = read(folder/f"{task}{group}.json")
            path = Path(r["original"])
            require(r["task"] == task and r["group"] == group and
                    hashlib.sha256(path.read_bytes()).hexdigest() == r["sha256"] and
                    path.read_bytes() == raw.encode(), "input mismatch")
            view = read(path.parent/"preview.json")["view"]
            require((path.parent/"prompt.txt").read_bytes().endswith((question+"\n"+view).encode()),
                    "prompt mismatch")
            events = [json.loads(line) for line in (path.parent/"events.jsonl").read_bytes().splitlines()]
            usage = r["usage"]
            require(events[-1]["usage"] == usage and
                    [e["item"]["text"] for e in events if e["type"] == "item.completed"
                     and e["item"]["type"] == "agent_message"][-1] == r["answer"], "event mismatch")
            cache = usage.get("cached_input_tokens")
            uncached = None if cache is None else usage["input_tokens"]-cache
            rows.append(dict(r, scientific_ok=answer_ok(task,r["answer"],expected),
                             uncached=uncached, cached=cache, input=usage["input_tokens"],
                             output=usage["output_tokens"], total=usage["input_tokens"]+usage["output_tokens"]))
    totals = {}
    for group in "AB":
        arm = [r for r in rows if r["group"] == group]
        totals[group] = {}
        for key in ("chars","input","cached","uncached","output","total","seconds","tool_seconds",
                    "calls","attempts","correct","scientific_ok"):
            vals = [r[key] for r in arm]
            totals[group][key] = round(sum(vals),4) if None not in vals else None
    return dict(model="gpt-6-luna", effort="medium", totals=totals, rows=rows)


if __name__ == "__main__":
    data = report(Path(sys.argv[1]))
    if len(sys.argv)>2:
        save(Path(sys.argv[2]),data)
    print(json.dumps(data["totals"],indent=2))

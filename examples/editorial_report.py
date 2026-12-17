"""Recompute the paired pilot from saved responses without invoking a model."""
import json
import sys
from pathlib import Path

from examples.editorial_trial import CASES, MODEL, score


def classify(base, trial):
    if not (base["within_budget"] and trial["within_budget"]):
        return "inconclusive"
    if (trial["confident_wrong"] > base["confident_wrong"]
            or trial["sensitivity"] < base["sensitivity"]
            or trial["precision"] < base["precision"]):
        return "regression"
    if (trial["per_million"] >= 1.10 * base["per_million"] > 0
            or trial["sensitivity"] - base["sensitivity"] >= 0.10 - 1e-12):
        return "requires_independent_quality_checks"
    return "no_improvement"


def compare(folder):
    report = {}
    for group in "ABCD":
        rows = []
        for task in range(1, len(CASES)+1):
            row = json.loads((folder / f"{task:02}-{group}.json").read_text(encoding="utf8"))
            labels = row["answer"]["labels"]
            usage = row["usage"]
            if (row["group"] != group or row["task"] != task or row["model"] != MODEL
                    or len(labels) != 4 or set(labels) - set("EVUevu")
                    or not row["answer"]["reason"].strip()
                    or not all(type(usage[k]) is int and usage[k] > 0
                               for k in ("input_tokens", "output_tokens"))):
                raise ValueError(f"Invalid trial {group} {task}")
            rows.append(row)
        result = score(rows)
        result["seconds"] = round(result["seconds"], 3)
        result["total_tokens"] = result["input_tokens"] + result["output_tokens"]
        result["cached_input"] = sum(r["usage"]["cached_input_tokens"] for r in rows)
        result["mismatches"] = [r["task"] for r in rows
                                if r["answer"]["labels"].upper() != CASES[r["task"]-1][1]]
        result["decision"] = classify(report["A"], result) if group != "A" else "baseline"
        report[group] = result
    return report


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), indent=2))

"""Run in each checkout with the same environment, from repository root."""
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from examples.cycle import fixture, verify_fixture
from lab.examples import run
from lab.workflow import start, state, submit


def trial(adaptive):
    with TemporaryDirectory() as tmp:
        folder = Path(tmp) / "heat"
        t = perf_counter()
        runs = {k: run(k) for k in ("math", "physics", "finance", "ai")}
        start(folder, "Heat equation, exp(cos x), t=0.08", "quick", "physics")
        s = state(folder)
        while s["stage"] != "done":
            verify_fixture(folder,s,runs["physics"]["result"]["linf"])
            if adaptive:
                from lab.adaptive import route
                for role in s["roles"]:
                    json.dumps(route(folder, s, role))
            s = submit(folder, fixture(s, runs["physics"]["result"]["linf"]))
        return (perf_counter()-t, {k: v["sha256"] for k, v in runs.items()},
                all(v["result"]["passed"] for v in runs.values()))


if __name__ == "__main__":
    adaptive = Path("lab/adaptive.py").exists()
    trial(adaptive)
    times, hashes, checks = zip(*(trial(adaptive) for _ in range(5)))
    print(json.dumps(dict(adaptive=adaptive, seconds=times, median=median(times),
                          hashes=hashes[0], reproducible=all(h == hashes[0] for h in hashes),
                          passed=all(checks), llm_calls=0), indent=2))

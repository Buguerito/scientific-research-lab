"""Post-pilot confirmation of the retained long-symbol route, using synthetic code."""
import sys
import time
from pathlib import Path

from examples.compact_trial import model
from lab.compact import preview
from lab.store import save, read


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    raw = ("def resolution():\n    return [\n" +
           "".join(f"        ({i}, {2*i}),\n" for i in range(1,81)) + "    ]\n").encode()
    task = "Sin herramientas, indica solo el segundo componente del par con primero 59.\n"
    # Reverse order relative to T01. Same model settings, one turn per arm.
    for group in "BA":
        file = folder / (group+".json")
        if file.exists():
            continue
        start = time.perf_counter()
        r = preview(raw, "symbol", "resolution", "synthetic-long", native=group=="A")
        elapsed = time.perf_counter()-start
        prompt = task + r["view"]
        dest = Path(r["original"]).parent
        (dest/"prompt.txt").write_bytes(prompt.encode())
        ans = model(prompt, dest)
        save(file,dict(**ans,group=group, original=r["original"], sha256=r["sha256"],
                       backend=r["backend"], chars=len(r["view"]), tool_seconds=elapsed,
                       seconds=time.perf_counter()-start, correct=ans["answer"].strip()=="118"))
    print([read(folder/(g+".json")) for g in "AB"])


if __name__ == "__main__":
    main(Path(sys.argv[1]))

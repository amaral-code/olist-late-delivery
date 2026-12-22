"""Compares results/numbers.json just written with the committed one. Used by CI, on another operating system."""

import json
import subprocess
from pathlib import Path

PATH = "results/numbers.json"


def leaves(value, name=""):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from leaves(v, f"{name}/{k}")
    else:
        yield name, value


old = dict(leaves(json.loads(subprocess.run(["git", "show", f"HEAD:{PATH}"], capture_output=True, text=True, check=True).stdout)))
new = dict(leaves(json.loads(Path(PATH).read_text(encoding="utf-8"))))
different = [k for k in old | new if (abs(old[k] - new[k]) > 0.0002 * max(1, abs(old[k])) if isinstance(old.get(k), float) and k in new else old.get(k) != new.get(k))]
if different:
    raise SystemExit("different from the repository: " + ", ".join(f"{k} {old.get(k)} -> {new.get(k)}" for k in different))
print(f"{len(new)} numbers equal to the repository")

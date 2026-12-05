"""Build only selected install part designs into the private working folder."""
import json
import runpy
import sys
from concurrent.futures import ThreadPoolExecutor

from layout import INSTALL, ROOT, WORK

build = runpy.run_path(str(ROOT / "build.py"))
shared = build["shared_params"]()


def build_part(name):
    part = json.loads((INSTALL / f"{name}.json").read_text())
    result, elapsed = build["run_script"](shared + part["commands"], save=WORK / "private" / f"{name}.sc")
    print(f"{name}: {elapsed:.2f} s", flush=True)
    if result.returncode:
        print(result.stderr, flush=True)
    return result.returncode


with ThreadPoolExecutor(max_workers=4) as pool:
    statuses = list(pool.map(build_part, sys.argv[1:]))
raise SystemExit(max(statuses, default=0))

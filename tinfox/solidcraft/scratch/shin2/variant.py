#!/usr/bin/env python3
"""Build a part script minus named features (and their sketches) into scratch/shin2/t_<tag>.sc.
usage: variant.py PART.json TAG FEATURE [FEATURE ...]"""
import json, sys, subprocess, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from build import shared_params
src, tag, drop = sys.argv[1], sys.argv[2], set(sys.argv[3:])
d = json.load(open(src))
cmds = [c for c in d["commands"] if c["params"].get("name") not in drop]
out = ROOT / "scratch/shin2" / f"t_{tag}.sc"
r = subprocess.run([str(ROOT / "bin/sc"), "run", "-", "--quiet", "--save", str(out)], input=json.dumps({"commands": shared_params() + cmds}), text=True, capture_output=True)
print(r.returncode, r.stderr[-500:], out)

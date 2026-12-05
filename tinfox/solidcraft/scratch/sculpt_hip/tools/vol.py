#!/usr/bin/env python3
"""vol.py part.json [feature-name ...]: volume of the part with the named features (and their sketches) dropped."""
import json, subprocess, sys, pathlib, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[3]
part = json.load(open(sys.argv[1]))
drop = set(sys.argv[2:])
p = json.load(open(ROOT / "params.json"))
cmds = [{"command": "parameters.add", "params": {"name": k, "expression": v}} for k, v in p.items() if not k.startswith("_")]
skip_sketch = None
for c in part["commands"]:
    nm = c["params"].get("name")
    if c["command"] == "sketch.create" and nm and any(nm.startswith(d.replace("s", "", 0)) and nm.endswith("Sk") and nm[:-2] in drop for d in drop):
        skip_sketch = nm
    if skip_sketch:
        if c["command"] == "sketch.finish":
            skip_sketch = None
        continue
    if nm in drop or c["params"].get("sketch") and c["params"]["sketch"][:-2] in drop:
        continue
    cmds.append(c)
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
    json.dump({"commands": cmds}, f)
out = f.name + ".o.json"
r = subprocess.run([str(ROOT / "bin" / "sc"), "eval", f.name, "--quiet", "--json-out", out], capture_output=True, text=True)
if r.returncode:
    print(r.stderr[-800:]); sys.exit(1)
d = json.load(open(out))
for b in d["bodies"]:
    print(b["name"], round(b["volume_mm3"]), round(b.get("mass_g", 0), 1), b["faces"])

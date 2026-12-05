#!/usr/bin/env python3
"""Leg-swap path check: the complete front-left leg module (roll motor, housing, carrier,
thigh, linkage, shin; leg straight) is moved +1.5 mm along X to free the hip sleeves, then
outward along Y while descending 0.35 mm per mm, against the complete body group.
Writes checks/leg_swap-results.json. Run after ./assemble.py --lite groups and ./assemble.py groups."""
import json, subprocess, pathlib, time, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import assemble as A
SC = str(ROOT / "bin" / "sc")
lite = ROOT / "build" / "asm_lite_fb"
hip = [A.P["hip_px"], A.P["roll_y"], 0]
module = [{"command": "component.insert_design", "params": {"path": str(lite / f"{g}.sc")}}
          for g in ("roll_fixed", "carrier_group", "thigh_group", "crank_group", "rod_group", "shin_group")]
mod_path = ROOT / "build" / "asm_lite_fb" / "leg_module.sc"
subprocess.run([SC, "run", "-", "--quiet", "--save", str(mod_path)], input=json.dumps({"commands": module}), text=True, check=True)
d = [0, 1, -0.35]
n = sum(x * x for x in d) ** 0.5
d = [x / n for x in d]
cmds = [
 {"command": "component.insert_design", "params": {"path": str(ROOT / "build/asm_fb/body_group.sc"), "name": "Body"}},
 {"command": "component.insert_design", "params": {"path": str(mod_path), "name": "LegModule", "translate": hip}},
 {"command": "inspect.interference", "params": {}},
 {"command": "inspect.sweep_clearance", "params": {"occurrence": "LegModule:1", "direction": [1, 0, 0], "from": 0, "to": 1.5, "step": 0.5, "against": ["Body:1"]}},
 {"command": "occurrence.move", "params": {"occurrence": "LegModule:1", "translate": [1.5, 0, 0]}},
 {"command": "inspect.sweep_clearance", "params": {"occurrence": "LegModule:1", "direction": d, "from": 0, "to": 225, "step": 2.5, "clearance": 1.0, "against": ["Body:1"]}},
]
out = ROOT / "scratch" / "frame_b" / "leg_swap-results.json"
t = time.time()
r = subprocess.run([SC, "run", "-", "--results", "--timings", "--quiet", "--json-out", str(out)],
                   input=json.dumps({"commands": cmds}), text=True, capture_output=True)
print("exit", r.returncode, f"{time.time()-t:.1f} s", r.stderr[-1500:])
res = json.loads(out.read_text())
res["solidcraft_version"] = subprocess.run([SC, "--version"], capture_output=True, text=True).stdout.strip()
out.write_text(json.dumps(res, indent=1))
for c, x in zip(cmds, res.get("results", [])):
    if c["command"].startswith("inspect."):
        print(c["command"], json.dumps({k: v for k, v in x.items() if k not in ("positions", "samples", "slowest")})[:900])

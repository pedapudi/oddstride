#!/usr/bin/env python3
"""Copy of checks/leg_swap.py on a private lite build: leg_swap_rr.py ASM_DIR OUT.json [LEG=FL|RL]"""
import json, subprocess, pathlib, time, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.argv, args = sys.argv[:1], sys.argv[1:]
import assemble as A
SC = str(ROOT / "bin" / "sc")
lite = pathlib.Path(args[0]); out = pathlib.Path(args[1]); leg = args[2] if len(args) > 2 else "FL"
sx = 1 if leg == "FL" else -1
hip = [sx * A.P["hip_px"], A.P["roll_y"], 0]
R = A.I3 if leg == "FL" else A.rot("y", 180)
module = [{"command": "component.insert_design", "params": {"path": str(lite / f"{g}.sc"), **({"matrix": A.mat(R)} if g in ("roll_fixed", "carrier_group") and leg != "FL" else {})}}
          for g in ("roll_fixed", "carrier_group", "thigh_group", "crank_group", "rod_group", "shin_group")]
mod_path = lite / f"leg_module_{leg}.sc"
subprocess.run([SC, "run", "-", "--quiet", "--save", str(mod_path)], input=json.dumps({"commands": module}), text=True, check=True)
d = [0, 1, -0.35]; n = sum(x * x for x in d) ** 0.5; d = [x / n for x in d]
cmds = [
 {"command": "component.insert_design", "params": {"path": str(lite / "body_group.sc"), "name": "Body"}},
 {"command": "component.insert_design", "params": {"path": str(mod_path), "name": "LegModule", "translate": hip}},
 {"command": "inspect.interference", "params": {}},
 {"command": "inspect.sweep_clearance", "params": {"occurrence": "LegModule:1", "direction": [sx, 0, 0], "from": 0, "to": 1.5, "step": 0.5, "against": ["Body:1"]}},
 {"command": "occurrence.move", "params": {"occurrence": "LegModule:1", "translate": [sx * 1.5, 0, 0]}},
 {"command": "inspect.sweep_clearance", "params": {"occurrence": "LegModule:1", "direction": d, "from": 0, "to": 225, "step": 2.5, "clearance": 1.0, "against": ["Body:1"]}},
]
t = time.time()
r = subprocess.run([SC, "run", "-", "--results", "--timings", "--quiet", "--json-out", str(out)],
                   input=json.dumps({"commands": cmds}), text=True, capture_output=True)
print("exit", r.returncode, f"{time.time()-t:.1f} s", r.stderr[-1500:])
res = json.loads(out.read_text())
for c, x in zip(cmds, res.get("results", [])):
    if c["command"].startswith("inspect."):
        print(c["command"], json.dumps({k: v for k, v in x.items() if k not in ("positions", "samples", "slowest")})[:1200])

#!/usr/bin/env python3
"""Frame A leg-swap path check (adapted from checks/leg_swap.py): a complete lite leg module of the
named leg (roll motor, housing, carrier, thigh, linkage, shin; joints at zero) is pulled outward along X
by PULL mm to free the hip sleeves, then outward along Y while descending 0.35 mm per mm, against the
complete frame A body group (packs, doors, head, cover). Body: build/asm_A_fa, legs: build/asm_lite_A_fa.
  python3 scratch/frame_a/leg_swap_a.py FL 1.5 [4.0 ...]   (also RR)"""
import json, subprocess, pathlib, time, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.argv, args = sys.argv[:1], sys.argv[1:]
import assemble as A
SC = str(ROOT / "bin" / "sc")
lite = ROOT / "build" / "asm_lite_A_fa"
body = ROOT / "build" / "asm_A_fa" / "body_group.sc"
leg, pulls = args[0], [float(x) for x in args[1:]] or [1.5]
sx, sy, Rroll, _ = A.LEGS[leg]
hip = (sx * A.P["hip_px"], sy * A.P["roll_y"], 0.0)
r = "" if sy > 0 else "_R"
module = [{"command": "component.insert_design", "params": {"path": str(lite / "roll_fixed.sc"), "matrix": A.mat(Rroll, hip)}},
          {"command": "component.insert_design", "params": {"path": str(lite / "carrier_group.sc"), "matrix": A.mat(Rroll, hip)}}]
module += [{"command": "component.insert_design", "params": {"path": str(lite / f"{g}{r}.sc"), "matrix": A.mat(A.I3, hip)}}
           for g in ("thigh_group", "crank_group", "rod_group", "shin_group")]
mod_path = lite / f"leg_module_{leg}.sc"
subprocess.run([SC, "run", "-", "--quiet", "--save", str(mod_path)], input=json.dumps({"commands": module}), text=True, check=True)
d = [0, sy * 1, -0.35]
n = sum(x * x for x in d) ** 0.5
d = [x / n for x in d]
for pull in pulls:
    cmds = [
     {"command": "component.insert_design", "params": {"path": str(body), "name": "Body"}},
     {"command": "component.insert_design", "params": {"path": str(mod_path), "name": "LegModule"}},
     {"command": "inspect.interference", "params": {"against": None} if False else {}},
     {"command": "inspect.sweep_clearance", "params": {"occurrence": "LegModule:1", "direction": [sx, 0, 0], "from": 0, "to": pull, "step": 0.5, "against": ["Body:1"]}},
     {"command": "occurrence.move", "params": {"occurrence": "LegModule:1", "translate": [sx * pull, 0, 0]}},
     {"command": "inspect.sweep_clearance", "params": {"occurrence": "LegModule:1", "direction": d, "from": 0, "to": 225, "step": 2.5, "clearance": 1.0, "against": ["Body:1"]}},
    ]
    out = ROOT / "scratch" / "frame_a" / f"leg_swap_{leg}_{pull}-results.json"
    t = time.time()
    res = subprocess.run([SC, "run", "-", "--results", "--quiet", "--json-out", str(out)],
                         input=json.dumps({"commands": cmds}), text=True, capture_output=True)
    print(f"== {leg} pull {pull}: exit", res.returncode, f"{time.time()-t:.1f} s", res.stderr[-800:])
    R = json.loads(out.read_text())
    R = R.get("results", []) if isinstance(R, dict) else R
    if len(R) > 2:
        ov = [(o["a"], o["b"], round(o.get("volume_mm3", 0), 2)) for o in R[2].get("interferences", [])]
        print(" static interferences (all pairs):", len(ov), ov[:12])
    for i in (3, 5):
        if len(R) > i:
            bad = [(p["a"], p["b"], p["min_clearance"], p["first_contact"]) for p in R[i]["pairs"]
                   if p["min_clearance"] is not None and p["min_clearance"] < (0.01 if i == 3 else 1.0)]
            print(" sweep", "pull" if i == 3 else "out", "steps", R[i].get("steps"), "pairs<limit:", bad[:12],
                  "nearest:", [(p["a"], p["b"], round(p["min_clearance"], 2)) for p in R[i]["pairs"][:3] if p["min_clearance"] is not None])

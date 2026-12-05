#!/usr/bin/env python3
"""Private clearance run: FR roll sweeps against Body + a stand-in -Y door slab at dY. usage: run_slab.py dY out.json"""
import json, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
dY = float(sys.argv[1]); out = sys.argv[2]
POSES = {"hip77.8_knee-133.6": (77.8, -133.6), "hip68_knee-140": (68, -140), "tucked_80_-150": (80, -150), "saved": None}
c = [{"command": "joint.limits", "params": {"joint": "FR_roll", "min": -90, "max": 90}},
     {"command": "solid.box", "params": {"length": 193, "width": 4, "height": 104, "center": [0, -(100 + dY + 2), 0],
                                         "operation": "new", "body_name": "SlabDoor", "name": "SlabDoor"}},
     {"command": "component.from_bodies", "params": {"bodies": ["SlabDoor"], "name": "SlabDoor"}}]
occ = ["FR_carrier", "FR_thigh", "FR_crank", "FR_rod", "FR_shin"]
tags = []
for p, hk in POSES.items():
    if hk:
        c += [{"command": "joint.drive", "params": {"joint": "FR_roll", "value": 0}},
              {"command": "joint.drive", "params": {"joint": "FR_knee", "value": hk[1]}},
              {"command": "joint.drive", "params": {"joint": "FR_hip", "value": hk[0]}}]
    for d, to in (("outward", -75), ("inward", 75)):
        c.append({"command": "joint.sweep", "params": {"joint": "FR_roll", "from": 0, "to": to, "step": 2, "occurrences": occ,
                  "against": ["Body", "SlabDoor"], "report_gaps": True, "budget_s": 600}})
        tags.append((p, d))
r = subprocess.run([str(ROOT / "bin/sc"), "run", "-", "--in", str(ROOT / "build/asm_lite/tinfox.sc"), "--results", "--quiet", "--json-out", out],
                   input=json.dumps({"commands": c}), text=True, capture_output=True)
print(r.returncode, r.stderr[-600:])
d = json.load(open(out)); res = d if isinstance(d, list) else d["results"]
sw = res[-len(tags):]
for (p, dr), x in zip(tags, sw):
    sb = x.get("stopped_by"); print(dY, p, dr, "stopped_at", x.get("stopped_at"), "by", (sb["a"], sb["b"]) if isinstance(sb, dict) else sb,
          "cap" if x.get("budget_ran_out") else "")

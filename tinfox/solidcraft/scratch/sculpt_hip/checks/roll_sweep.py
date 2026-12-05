#!/usr/bin/env python3
"""Carrier at several roll angles against the fixed roll group (housing, retainer, M3 head ring).
usage: roll_sweep.py [suffix]  -> smallest gap per angle"""
import json, math, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[3]
sfx = sys.argv[1] if len(sys.argv) > 1 else ""
angles = [-11, -5, 0, 15, 30, 45, 51, 90, 135, 180, 225, 270, 315]
res = {}
tmp = pathlib.Path("/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad")
for a in angles:
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    cmds = [{"command": "component.insert_design", "params": {"path": str(ROOT / "build" / f"{p}{sfx}.sc")}} for p in ("roll_housing", "roll_retainer")]
    cmds.append({"command": "component.insert_design", "params": {"path": str(ROOT / "build" / f"carrier{sfx}.sc"), "matrix": [1, 0, 0, 0, 0, c, -s, 0, 0, s, c, 0]}})
    cmds += [{"command": "solid.cylinder", "params": {"radius": 39.25, "height": 3, "base": [-50.45, 0, 0], "axis": "X", "operation": "new", "name": "HO", "body_name": "M3HeadSweep"}},
             {"command": "solid.cylinder", "params": {"radius": 33.75, "height": 5, "base": [-51.45, 0, 0], "axis": "X", "operation": "cut", "name": "HI", "targets": ["M3HeadSweep"]}},
             {"command": "inspect.clearance", "params": {"clearance": 5, "nearest": 3}}]
    (tmp / "rs.json").write_text(json.dumps({"commands": cmds}))
    subprocess.run([str(ROOT / "bin" / "sc"), "run", str(tmp / "rs.json"), "--quiet", "--results", "--json-out", str(tmp / "rs.o.json")], capture_output=True)
    cl = json.load(open(tmp / "rs.o.json"))[-1]
    ov = [(o["a"], o["b"], round(o["volume_mm3"], 3)) for o in cl.get("overlaps", []) if {o["a"], o["b"]} != {"M3HeadSweep", "RollRetainer"}]
    near = sorted([n for n in cl.get("near", []) if "Carrier" in (n["a"], n["b"])], key=lambda n: n["distance_mm"])
    print(f"roll {a:5}: overlaps {ov}  nearest " + ", ".join(f"{n['a'] if n['a']!='Carrier' else n['b']} {n['distance_mm']:.2f}" for n in near[:3]))

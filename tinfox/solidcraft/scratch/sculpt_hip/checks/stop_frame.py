#!/usr/bin/env python3
"""Carrier rotated about the roll axis against the built end frame (FL leg frame).
usage: stop_frame.py carrier.sc angle ...   -> smallest gap or overlap per angle, and the contact point"""
import json, math, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[3]
P = json.loads((ROOT / "params.json").read_text())
hip_px = float(P["hip_px"].split()[0]); roll_y = float(P["roll_y"].split()[0])
tmp = pathlib.Path("/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad")
sc = str(pathlib.Path(sys.argv[1]).resolve())
for a in map(float, sys.argv[2:]):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    cmds = [{"command": "component.insert_design", "params": {"path": str(ROOT / "build" / "end_frame.sc"), "matrix": [1, 0, 0, -hip_px, 0, 1, 0, -roll_y, 0, 0, 1, 0]}},
            {"command": "component.insert_design", "params": {"path": sc, "matrix": [1, 0, 0, 0, 0, c, -s, 0, 0, s, c, 0]}},
            {"command": "inspect.clearance", "params": {"clearance": 10, "nearest": 2}}]
    (tmp / "sf.json").write_text(json.dumps({"commands": cmds}))
    subprocess.run([str(ROOT / "bin" / "sc"), "run", str(tmp / "sf.json"), "--quiet", "--results", "--json-out", str(tmp / "sf.o.json")], capture_output=True)
    cl = json.load(open(tmp / "sf.o.json"))[-1]
    ov = [o for o in cl.get("overlaps", []) if "Carrier" in (o["a"], o["b"])]
    near = sorted([n for n in cl.get("near", []) if "Carrier" in (n["a"], n["b"])], key=lambda n: n["distance_mm"])
    if ov:
        print(f"roll {a:7.2f}: OVERLAP {sum(o['volume_mm3'] for o in ov):.2f} mm3")
    elif near:
        n = near[0]; print(f"roll {a:7.2f}: gap {n['distance_mm']:.3f} mm at {[round(v,2) for v in n.get('from', [])]}")
    else:
        print(f"roll {a:7.2f}: nothing within 10 mm")

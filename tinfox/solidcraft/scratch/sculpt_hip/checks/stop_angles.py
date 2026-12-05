#!/usr/bin/env python3
"""Roll-stop check: the carrier rotated about the roll axis (leg X) against a stand-in landing/lip
block (body X 175.5..184, |Y| <= 40.8, Z 31..42.8 -> leg x -46.4..-37.9, y -108.8..-27.2).
usage: stop_angles.py carrier.sc angle [angle ...]   -> gap (mm) per angle"""
import json, math, subprocess, sys, pathlib, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[3]
sc = sys.argv[1]
angles = [float(a) for a in sys.argv[2:]]
P = {"hip_px": 221.9, "roll_y": 68.0}
x0, x1 = 175.5 - P["hip_px"], 184.0 - P["hip_px"]
y0, y1 = -40.8 - P["roll_y"], 40.8 - P["roll_y"]
import os
Z0 = float(os.environ.get("BLOCK_Z0", "31"))
cmds = [{"command": "solid.box", "params": {"corner": [x0, y0, Z0], "length": x1 - x0, "width": y1 - y0, "height": 42.8 - Z0,
                                            "operation": "new", "body_name": "Block", "name": "Block"}}]
for a in angles:
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    cmds.append({"command": "component.insert_design", "params": {"path": str(pathlib.Path(sc).resolve()), "name": f"R{a:g}".replace('.', 'p').replace('-', 'm'),
                 "matrix": [1, 0, 0, 0, 0, c, -s, 0, 0, s, c, 0]}})
names = ["Carrier"] + [f"Carrier ({k})" for k in range(2, len(angles) + 1)]
cmds.append({"command": "inspect.clearance", "params": {"pairs": [[n, "Block"] for n in names], "clearance": 50}})
tmp = pathlib.Path("/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad")
tmp.mkdir(parents=True, exist_ok=True)
f = tmp / "stop_angles.json"; f.write_text(json.dumps({"commands": cmds}))
out = tmp / "stop_angles.o.json"
r = subprocess.run([str(ROOT / "bin" / "sc"), "run", str(f), "--quiet", "--results", "--json-out", str(out)], capture_output=True, text=True)
if r.returncode:
    print(r.stderr[-1500:]); sys.exit(1)
cl = json.load(open(out))[-1]
gap = {}
for o in cl.get("overlaps", []):
    gap[o["a"] if o["b"] == "Block" else o["b"]] = -o["volume_mm3"]
for nr in cl.get("near", []):
    k = nr["a"] if nr["b"] == "Block" else nr["b"]
    if k not in gap:
        gap[k] = nr["distance_mm"]
        gap[k + "_pt"] = nr.get("from")
for a, n in zip(angles, names):
    g = gap.get(n)
    print(f"roll {a:7.2f} deg: " + ("OVERLAP vol %.2f mm3" % -g if g is not None and g < 0 else f"gap {g:.3f} mm" if g is not None else "gap > 50 mm"),
          "at", [round(v, 2) for v in gap.get(n + "_pt") or []])

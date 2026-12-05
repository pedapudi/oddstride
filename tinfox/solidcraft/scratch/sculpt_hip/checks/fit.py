#!/usr/bin/env python3
"""Static fit of the hip roll group: housing + retainer + stock + carrier + two 6810 stand-ins +
M3 x 35 head envelope (9 heads on r 36.5 as a ring) + 6 M4 head stand-ins in their seats.
usage: fit.py [suffix]   (suffix of build/<part><suffix>.sc, e.g. _wip)"""
import json, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[3]
sfx = sys.argv[1] if len(sys.argv) > 1 else ""
hx0, w, gap, rt = -76.45, 7.0, 7.0, 5.0
seat = hx0 + 2 * w + gap + rt          # M3 head seat on the retainer
jx = hx0 + 2 * w + gap + 1.95          # M4 head seat in the carrier
cmds = [{"command": "component.insert_design", "params": {"path": str(ROOT / "build" / f"{p}{sfx if p != 'roll_stock' else ''}.sc")}}
        for p in ("roll_housing", "carrier", "roll_retainer", "roll_stock")]
def ring(name, r_out, r_in, x0, h):
    return [{"command": "solid.cylinder", "params": {"radius": r_out, "height": h, "base": [x0, 0, 0], "axis": "X", "operation": "new", "name": name + "OD", "body_name": name}},
            {"command": "solid.cylinder", "params": {"radius": r_in, "height": h + 2, "base": [x0 - 1, 0, 0], "axis": "X", "operation": "cut", "name": name + "ID", "targets": [name]}}]
cmds += ring("Bearing1", 32.5, 25, hx0, w) + ring("Bearing2", 32.5, 25, hx0 + w + gap, w)
cmds += ring("M3HeadSweep", 36.5 + 2.75, 36.5 - 2.75, seat, 3.0)   # swept by the rotating carrier
import math
for k in range(9):
    a = math.radians(40 * k)
    cmds.append({"command": "solid.cylinder", "params": {"radius": 2.75, "height": 3.0, "base": [seat, 36.5 * math.cos(a), 36.5 * math.sin(a)],
                 "axis": "X", "operation": "new", "name": f"M3Head{k}", "body_name": f"M3Head{k}"}})
for k in range(6):
    a = math.radians(60 * k)
    cmds.append({"command": "solid.cylinder", "params": {"radius": 3.5, "height": 4.0, "base": [jx, 12 * math.cos(a), 12 * math.sin(a)], "axis": "X",
                 "operation": "new", "name": f"M4Head{k}", "body_name": f"M4Head{k}"}})
cmds += [{"command": "inspect.interference", "params": {}},
         {"command": "inspect.clearance", "params": {"clearance": 3, "nearest": 3}}]
tmp = pathlib.Path("/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad")
(ROOT / "scratch" / "sculpt_hip" / "checks" / "fit_script.json").write_text(json.dumps({"commands": cmds}, indent=1))
out = tmp / "fit.o.json"
r = subprocess.run([str(ROOT / "bin" / "sc"), "run", str(ROOT / "scratch" / "sculpt_hip" / "checks" / "fit_script.json"), "--quiet", "--results", "--json-out", str(out)], capture_output=True, text=True)
if r.returncode:
    print(r.stderr[-2000:]); sys.exit(1)
res = json.load(open(out))
intf, cl = res[-2], res[-1]
print("interference:", json.dumps({k: v for k, v in intf.items() if k in ("clear", "pairs", "collisions", "overlaps", "count")})[:1500])
ign = lambda a, b: {a, b} == {"M3HeadSweep", "RollRetainer"} or ("M3Head" in a and "M3Head" in b)
print("overlaps:", [(o["a"], o["b"], round(o["volume_mm3"], 3)) for o in cl.get("overlaps", []) if not ign(o["a"], o["b"])])
near = sorted(cl.get("near", []), key=lambda n: n["distance_mm"])
for n in [n for n in near if not ign(n["a"], n["b"]) and n["distance_mm"] > 1e-6][:25]:
    print(f"  {n['a']:>16} - {n['b']:<16} {n['distance_mm']:.3f} mm at {[round(v,1) for v in n.get('from', [])]}")

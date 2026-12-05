#!/usr/bin/env python3
"""Static fit check of the shin halves: real pushrod (build/pushrod.sc) turned about the rocker pin to the shin-frame
positions for knee -48 / -102 / -156 (the rod stays parallel to the thigh, so in the shin frame it turns by minus the
knee angle), the real pivot sleeve on the rocker pin, and thigh-cheek stand-in plates y 46..54 and 88..96.
usage: check.py [SUFFIX]   (shin_inner{SUFFIX}.sc, shin_outer{SUFFIX}.sc from build/)"""
import json, math, subprocess, sys, pathlib, time
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from build import shared_params
suf = sys.argv[1] if len(sys.argv) > 1 else ""
P = {k: float(v.split()[0]) for k, v in json.loads((ROOT / "params.json").read_text()).items()
     if not k.startswith("_") and v.split()[0].replace(".", "").replace("-", "").isdigit()}
KZ = -P["thigh_len"]; PX = P["crank_r"] * math.cos(math.radians(78)); PZ = KZ + P["crank_r"] * math.sin(math.radians(78))
def roty(a, cx=0.0, cz=0.0):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [c, 0, s, cx - c * cx - s * cz, 0, 1, 0, 0, -s, 0, c, cz + s * cx - c * cz]
def ins(path, name, m=None):
    p = {"path": str(ROOT / "build" / path), "name": name}
    if m: p["matrix"] = m
    return {"command": "component.insert_design", "params": p}
cmds = shared_params() + [ins(f"shin_inner{suf}.sc", "ShinIn"), ins(f"shin_outer{suf}.sc", "ShinOut"), ins("shin_spine.sc", "Spine"), ins("foot.sc", "Foot"), ins("brg_6201.sc", "BrgA", [1,0,0,0, 0,0,1,54.6, 0,-1,0,KZ]), ins("brg_6201.sc", "BrgB", [1,0,0,0, 0,0,1,77.4, 0,-1,0,KZ]), ins("knee_stock.sc", "Stock"),
                          ins("pivot_sleeve.sc", "RockerPivotSleeve", [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, KZ])]
knees = (-48, -102, -156)
for k in knees:
    cmds.append(ins("pushrod.sc", f"Rod{-k}", roty(-k, PX, PZ)))
for nm, y in (("CheekIn", "(cheek_in_y0 + cheek_in_y1)/2"), ("CheekOut", "(cheek_out_y0 + cheek_out_y1)/2")):
    cmds.append({"command": "solid.box", "params": {"length": "90 mm", "width": "8 mm", "height": "90 mm",
                 "center": ["0 mm", y, "knee_z"], "operation": "new", "body_name": nm}})
r0 = subprocess.run([str(ROOT / "bin/sc"), "run", "-", "--results", "--quiet", "--json-out", "/dev/stdout"],
                    input=json.dumps({"commands": cmds}), capture_output=True, text=True)
res = json.loads(r0.stdout); names = {}
for c, r in zip(cmds, res):
    if c["command"] == "component.insert_design":
        names[c["params"]["name"]] = r["created_bodies"]
shin = names["ShinIn"] + names["ShinOut"] + names["Spine"] + names["BrgA"] + names["BrgB"] + names["Stock"]
rods = [b for k in knees for b in names[f"Rod{-k}"]]
others = names["RockerPivotSleeve"] + rods + ["CheekIn", "CheekOut"] + names["Foot"]
cmds += [{"command": "inspect.interference", "params": {"bodies": shin, "against": shin + others}},
         {"command": "inspect.clearance", "params": {"pairs": [[a_, b_] for i_, a_ in enumerate(shin) for b_ in shin[i_ + 1:]] + [[s, o] for s in shin for o in others], "clearance": 30}}]
t = time.time()
r = subprocess.run([str(ROOT / "bin/sc"), "run", "-", "--results", "--quiet", "--json-out", "/dev/stdout"],
                   input=json.dumps({"commands": cmds}), capture_output=True, text=True)
if r.returncode: print(r.stderr[-2000:]); sys.exit(1)
res = json.loads(r.stdout); intf, clr = res[-2], res[-1]
print(f"run {time.time() - t:.1f} s; bodies: shin {shin}, rods {rods}, sleeve {names['RockerPivotSleeve']}")
print(f"interference: candidate pairs {intf.get('pairs_candidate')}, intersected {intf.get('pairs_intersected')}, unchecked {len(intf.get('unchecked', []))}")
for o in intf.get("interferences", []):
    print(f"  OVERLAP {o['a']} x {o['b']}: {o.get('volume_mm3', 0):.3f} mm3")
print(f"clearance: pairs {clr['pairs_checked']}, unchecked {clr['unchecked_count']}, overlaps {len(clr['overlaps'])}")
for o in clr["overlaps"]:
    print(f"  OVERLAP {o['a']} x {o['b']}: {o['volume_mm3']:.3f} mm3")
lab = {b: f"rod knee {-int(k[3:])}" for k in [f'Rod{-kk}' for kk in knees] for b in names[k]}
for n in sorted(clr["near"], key=lambda n: (n["a"], n["b"])):
    a, b = n["a"], n["b"]
    print(f"  {a} - {lab.get(b, b)}: {n['distance_mm']:.3f} mm")

#!/usr/bin/env python3
"""Fit check for the shin group: inserts the built shin halves and foot, adds
stand-ins (6001 bearings, thigh cheek plates, rod eye + stem at several knee
angles, pivot/clamp sleeves, screw heads, nuts, knee spacer and sleeve), then runs
inspect.interference and inspect.clearance.

  python3 scratch/shin/check.py [--build-dir build] [--param NAME=EXPR ...]
"""
import json, subprocess, sys, pathlib, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from build import shared_params

args = sys.argv[1:]
bdir = ROOT / "build"
if "--build-dir" in args:
    i = args.index("--build-dir"); bdir = pathlib.Path(args[i + 1]); del args[i:i + 2]


def C(cmd, **p):
    return {"command": cmd, "params": p}


PIN = ["crank_px", "rod_y", "knee_z + crank_pz"]
cmds = shared_params()
for part in ("shin_inner", "shin_outer", "foot"):
    cmds.append(C("component.insert_design", path=str(bdir / f"{part}.sc")))


def ring(name, od, idd, y0, h, x="0 mm", z="knee_z"):
    out = [C("solid.cylinder", diameter=od, height=h, base=[x, y0, z], axis="Y",
             operation="new", body_name=name)]
    if idd:
        out.append(C("solid.cylinder", diameter=idd, height=f"{h} + 2 mm",
                     base=[x, f"{y0} - 1 mm", z], axis="Y", operation="cut", targets=[name]))
    return out


# knee: bearings, spacer, axle sleeve
cmds += ring("BrgIn", "knee_brg_od", "knee_brg_id", "cheek_in_y1 + knee_shim", "knee_brg_w")
cmds += ring("BrgOut", "knee_brg_od", "knee_brg_id", "cheek_out_y0 - knee_shim - knee_brg_w", "knee_brg_w")
cmds += ring("KneeSpacer", "15 mm", "knee_axle_od", "cheek_in_y1 + knee_shim + knee_brg_w",
             "cheek_out_y0 - cheek_in_y1 - 2*knee_shim - 2*knee_brg_w")
cmds += ring("KneeSleeve", "knee_axle_od", "knee_bolt_d", "cheek_in_y0", "cheek_out_y1 - cheek_in_y0")
# thigh cheek plates
for nm, y in (("CheekIn", "(cheek_in_y0 + cheek_in_y1)/2"), ("CheekOut", "(cheek_out_y0 + cheek_out_y1)/2")):
    cmds.append(C("solid.box", length="90 mm", width="8 mm", height="90 mm",
                  center=["0 mm", y, "knee_z"], operation="new", body_name=nm))
# pivot hardware: sleeve 6 x 18.6, M4 head D7 x 4, nylock as D7 x 5 (hex flats)
seat_in, seat_out = "rod_y - fork_seat_span/2", "rod_y + fork_seat_span/2"
cmds += ring("PivotSleeve", "pivot_sleeve_od", "4 mm", seat_in, "fork_seat_span", PIN[0], PIN[2])
cmds += ring("PivotHead", "7 mm", None, seat_out, "4 mm", PIN[0], PIN[2])
cmds += ring("PivotNut", "7 mm", None, f"{seat_in} - 5 mm", "5 mm", PIN[0], PIN[2])
# clamp hardware
for i, z in ((1, "knee_z - 37 mm"), (2, "knee_z - 105 mm")):
    s_out = "shin_y1 - 4.4 mm"
    s_in = f"{s_out} - fork_seat_span"
    cmds += ring(f"ClampSleeve{i}", "sleeve_od", "4.5 mm", s_in, "fork_seat_span", "0 mm", z)
    cmds += ring(f"ClampHead{i}", "7 mm", None, s_out, "4 mm", "0 mm", z)
    cmds += ring(f"ClampNut{i}", "7 mm", None, f"{s_in} - 5 mm", "5 mm", "0 mm", z)
# rod eye + stem stand-ins; in the shin frame the rod is turned by -knee about the pin
angles = list(range(-48, -157, -6))
for k in (-48, -102, -156):
    assert k in angles
rods = []
probes = []
for a in angles:
    eye, stem = f"RodEye{-a:03d}", f"RodStem{-a:03d}"
    rods += [eye, stem]
    cmds += ring(eye, "rod_eye_d", None, "rod_y - rod_t/2", "rod_t", PIN[0], PIN[2])
    cmds.append(C("solid.box", length="9.5 mm", width="rod_t", height="160 mm",
                  center=[PIN[0], "rod_y", "knee_z + crank_pz + 80 mm"], operation="new", body_name=stem))
    # in-plane probe: same outline, 0.2 thick on the split plane, so the distance it reports
    # is the clearance to the slot walls, not the 1.2 face gap to the fork cheeks
    pe, ps = f"ProbeEye{-a:03d}", f"ProbeStem{-a:03d}"
    probes += [pe, ps]
    cmds += ring(pe, "rod_eye_d", None, "shin_split_y - 0.1 mm", "0.2 mm", PIN[0], PIN[2])
    cmds.append(C("solid.box", length="9.5 mm", width="0.2 mm", height="160 mm",
                  center=[PIN[0], "shin_split_y", "knee_z + crank_pz + 80 mm"], operation="new", body_name=ps))
    cmds.append(C("solid.move", bodies=[eye, stem, pe, ps], axis=[0, 1, 0], angle=f"{-a} deg",
                  origin=[PIN[0], "0 mm", PIN[2]]))

shin = ["ShinInner", "ShinOuter"]
others = ["BrgIn", "BrgOut", "KneeSpacer", "KneeSleeve", "CheekIn", "CheekOut", "PivotSleeve",
          "PivotHead", "PivotNut", "ClampSleeve1", "ClampHead1", "ClampNut1", "ClampSleeve2",
          "ClampHead2", "ClampNut2", "Foot"]
cmds.append(C("inspect.interference", bodies=shin, against=["ShinOuter", "Foot"] + others[:-1] + rods + probes))
pairs = [["ShinInner", "ShinOuter"]] + [[s, o] for s in shin for o in others] + [[s, r] for s in shin for r in rods + probes]
cmds.append(C("inspect.clearance", pairs=pairs, clearance=50))

t = time.time()
r = subprocess.run([str(ROOT / "bin/sc"), "run", "-", "--results", "--quiet", "--json-out", "/dev/stdout"]
                   + sum((["--param", p] for p in args), []),
                   input=json.dumps({"commands": cmds}), capture_output=True, text=True)
dt = time.time() - t
if r.returncode:
    print(r.stdout[-2000:], r.stderr[-3000:]); sys.exit(1)
res = json.loads(r.stdout)
intf, clr = res[-2], res[-1]
print(f"run {dt:.1f} s; interference: pairs_candidate {intf.get('pairs_candidate')} "
      f"intersected {intf.get('pairs_intersected')} unchecked {len(intf.get('unchecked', []))}")
for o in intf.get("interferences", []):
    print(f"  OVERLAP {o['a']} x {o['b']}: {o.get('volume_mm3', o.get('volume')):.3f} mm3")
if not intf.get("interferences"):
    print("  no overlaps")
near = {tuple(sorted((n["a"], n["b"]))): n for n in clr["near"]}
print(f"clearance: pairs {clr['pairs_checked']} unchecked {clr['unchecked_count']} overlaps {len(clr['overlaps'])}")
for o in clr["overlaps"]:
    print(f"  OVERLAP {o['a']} x {o['b']}: {o['volume_mm3']:.3f} mm3")
rows = {}
for a, b in pairs:
    n = near.get(tuple(sorted((a, b))))
    rows.setdefault(b if a in shin else a, {})[a if a in shin else b] = (
        None if n is None else round(n["distance_mm"], 3))
for b, d in rows.items():
    if b.startswith(("RodStem", "ProbeEye", "ProbeStem")):
        continue
    if b.startswith("RodEye"):
        k = b[6:]
        m = lambda n: min(v for v in rows[n].values() if v is not None)
        print(f"  knee -{int(k)}: rod eye/stem min {m('RodEye' + k)}/{m('RodStem' + k)}"
              f"  in-plane eye/stem {rows['ProbeEye' + k]} / {rows['ProbeStem' + k]}")
    else:
        print(f"  {b}: {d}")

#!/usr/bin/env python3
"""Linkage sweep in the thigh frame: crank (+ its pin sleeve), pushrod, rocker pin sleeve and shin group at knee kd,
placed exactly as assemble.py places them (hip pitch moves thigh, crank, rod and shin together, so it is not swept).
inspect.clearance of the moving linkage against the thigh halves, fork plates, knee axle sleeve, shin halves and spine.
usage: sweep.py [kd ...]  (default -48..-156 step 2); writes views/sweep.json"""
import json, math, subprocess, sys, pathlib
H = pathlib.Path(__file__).resolve().parent; ROOT = H.parents[1]; SC = str(ROOT / "bin/sc"); V = H / "views"; B = ROOT / "build"
KZ, CR, PH = -170.0, 28.0, 78.0
def roty(a, cx=0.0, cz=0.0):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [[c, 0, s, cx - c * cx - s * cz], [0, 1, 0, 0], [-s, 0, c, cz + s * cx - c * cz]]
def mul(A, Bm):
    A4 = A + [[0, 0, 0, 1]]; B4 = Bm + [[0, 0, 0, 1]]
    return [[sum(A4[i][k] * B4[k][j] for k in range(4)) for j in range(4)] for i in range(3)]
T = lambda x, y, z: [[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, z]]
RX = [[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]]          # rot x -90: bearing axis Z -> +y
ins = lambda p, n, M: {"command": "component.insert_design", "params": {"path": str(B / f"{p}.sc"), "name": n, "matrix": [v for r in M for v in r]}}
MOVING = ["InputCrank", "Pushrod", "PivotSleeve"]
FIXED = ["ThighInner", "ThighOuter", "ThighForkPlate", "KneeAxleSleeve", "ShinInner", "ShinOuter", "ShinSpine", "KneeStatorRing", "RS02"]
def comp(kd):
    a0, a1 = math.radians(PH), math.radians(PH - kd)
    rod = T(CR * (math.cos(a1) - math.cos(a0)), 0, CR * (math.sin(a1) - math.sin(a0))); sh = roty(kd, 0, KZ); I = T(0, 0, 0)
    return [ins("thigh_inner", "ThI", I), ins("thigh_outer", "ThO", I), ins("thigh_fork_plate", "PlI", I),
            ins("thigh_fork_plate", "PlO", T(0, 39, 0)), ins("knee_stock", "Stock", I), ins("knee_stator_ring", "Ring", I),
            ins("rs02_envelope", "Mot", [[1, 0, 0, 0], [0, 0, 1, 57.4], [0, -1, 0, 0]]),
            ins("input_crank", "Crank", roty(kd)), ins("pivot_sleeve", "CrankPin", roty(kd)), ins("pushrod", "Rod", rod),
            ins("shin_inner", "ShI", sh), ins("shin_outer", "ShO", sh), ins("shin_spine", "Spine", sh),
            ins("pivot_sleeve", "RockerPin", mul(sh, T(0, 0, KZ))),
            {"command": "inspect.clearance", "params": {"bodies": MOVING + ["ShinInner", "ShinOuter"], "clearance": 4.0, "against": FIXED + MOVING}}]
angles = [float(a) for a in sys.argv[1:]] or [float(a) for a in range(-48, -157, -2)]
out, procs = {}, []
def drain(p, kd):
    o, e = p.communicate()
    if p.returncode: print(kd, "FAILED", e[-400:]); return
    out[kd] = json.loads(o)[-1]
for kd in angles:
    js = V / f"sw_{int(-kd)}.json"; js.write_text(json.dumps({"commands": comp(kd)}))
    procs.append((subprocess.Popen([SC, "run", str(js), "--results"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True), kd))
    if len(procs) >= 4: drain(*procs.pop(0))
for p, kd in procs: drain(p, kd)
(V / "sweep.json").write_text(json.dumps(out))
print(json.dumps(out[angles[0]], indent=0)[:2500])

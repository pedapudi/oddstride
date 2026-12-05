#!/usr/bin/env python3
"""Cheap geometric guard: WIP thigh halves + ring + knee motor + real crank + pushrod + WIP shin/foot at knee
-48, -102, -156 (one composite per angle, run in parallel), inspect.interference; prints overlapping pairs."""
import json, subprocess, sys, pathlib, math
H = pathlib.Path(__file__).parent; ROOT = H.parents[1]; SC = str(ROOT / "bin/sc")
sys.path.insert(0, str(H)); import importlib.util
spec = importlib.util.spec_from_file_location("view", H / "view.py")
def wip(n):
    p = ROOT / "scratch/leg_layout/wip" / f"{n}.sc"
    return p if p.exists() else ROOT / "build" / f"{n}.sc"
ins = lambda path, name=None, m=None: {"command": "component.insert_design", "params": {k: v for k, v in [("path", str(path)), ("name", name), ("matrix", m)] if v is not None}}
def roty(a, cx=0.0, cz=0.0):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [c, 0, s, cx - c * cx - s * cz, 0, 1, 0, 0, -s, 0, c, cz + s * cx - c * cz]
def comp(kd):
    kz = -170.0; ph = math.radians(78)
    dx = 28 * math.cos(math.radians(78 - kd)) - 28 * math.cos(ph); dz = 28 * math.sin(math.radians(78 - kd)) - 28 * math.sin(ph)
    mot = [1, 0, 0, 0, 0, 0, 1, 57.4, 0, -1, 0, 0]
    return [ins(wip("thigh_inner"), "ThI"), ins(ROOT / "build/knee_stator_ring.sc", "Ring"), ins(wip("thigh_outer"), "ThO"),
            ins(wip("thigh_fork_plate"), "PlI"), ins(wip("thigh_fork_plate"), "PlO", [1, 0, 0, 0, 0, 1, 0, 39, 0, 0, 1, 0]),
            ins(ROOT / "build/rs02_envelope.sc", "KneeMotor", mot),
            ins(ROOT / "build/input_crank.sc", "Crank", roty(kd)),
            ins(ROOT / "build/pushrod.sc", "Rod", [1, 0, 0, dx, 0, 1, 0, 0, 0, 0, 1, dz]),
            ins(wip("shin_inner"), "ShI", roty(kd, 0, kz)), ins(wip("shin_outer"), "ShO", roty(kd, 0, kz)),
            ins(wip("foot"), "Foot", roty(kd, 0, kz)), ins(ROOT / "build/shin_spine.sc", "Spine", roty(kd, 0, kz)),
            {"command": "inspect.interference", "params": {"skip_within": "occurrence", "budget_s": 60,
              "exclude_pairs": [["Ring:1", "KneeMotor:1"], ["Crank:1", "Rod:1"], ["Rod:1", "ShI:1"], ["Rod:1", "ShO:1"],
                                ["ShI:1", "ShO:1"], ["ShI:1", "Foot:1"], ["ShO:1", "Foot:1"], ["Crank:1", "KneeMotor:1"], ["Spine:1", "ShI:1"], ["Spine:1", "ShO:1"], ["Spine:1", "Foot:1"], ["Spine:1", "Rod:1"]]}},
            {"command": "inspect.clearance", "params": {"bodies": ["ThighInner", "ThighOuter", "ShinInner", "ShinOuter", "Foot"], "clearance": 2.0,
              "against": ["InputCrank", "Pushrod", "ShinInner", "ShinOuter", "Foot", "ThighForkPlate", "ShinSpine", "KneeStatorRing", "RS02"]}}]
angles = [float(a) for a in (sys.argv[1:] or ["-48", "-102", "-156"])]
procs = {}
for kd in angles:
    js = ROOT / "scratch/leg_layout/views" / f"guard_{int(kd)}.json"; js.write_text(json.dumps({"commands": comp(kd)}))
    procs[kd] = subprocess.Popen([SC, "run", str(js), "--results"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
for kd, p in procs.items():
    out, err = p.communicate()
    if p.returncode: print(kd, "FAILED", err[-500:]); continue
    allr = json.loads(out); res = allr[-2]; cl = allr[-1]
    print(f"knee {kd:+.0f}: candidates {res.get('pairs_candidate')} intersected {res.get('pairs_intersected')} "
          f"unchecked {len(res.get('unchecked', []))} ms {round(res.get('ms', 0))}")
    for it in res.get("interferences", []):
        print(f"   {it['a']} x {it['b']}: {it.get('volume_mm3', 0):.1f} mm3  centre {[round(v, 1) for v in it.get('center', [])]}")
    for it in cl.get("near", []):
        print(f"   near {it['a']} - {it['b']}: {it.get('distance_mm', 0):.2f} mm at {[round(v, 1) for v in (it.get('point_a') or [])]}")

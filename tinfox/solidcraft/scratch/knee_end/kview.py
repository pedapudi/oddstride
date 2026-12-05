#!/usr/bin/env python3
"""Leg composite (thigh halves + plates from wip/ or build/, ring, motor envelope, crank, rod, shin, foot) at knee angle,
snapshots of the knee end. usage: kview.py tag knee_deg view[,view] [W]   views: kout kin krear kside side out in"""
import json, subprocess, sys, pathlib, math
H = pathlib.Path(__file__).parent; ROOT = H.parents[1]; SC = str(ROOT / "bin/sc")
tag = sys.argv[1]; kd = float(sys.argv[2]); views = sys.argv[3].split(","); W = int(sys.argv[4]) if len(sys.argv) > 4 else 900
def wip(n):
    p = H / "wip" / f"{n}.sc"
    return p if p.exists() else ROOT / "build" / f"{n}.sc"
ins = lambda path, name=None, m=None: {"command": "component.insert_design", "params": {k: v for k, v in [("path", str(path)), ("name", name), ("matrix", m)] if v is not None}}
def roty(a, cx=0.0, cz=0.0):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [c, 0, s, cx - c * cx - s * cz, 0, 1, 0, 0, -s, 0, c, cz + s * cx - c * cz]
kz = -170.0
dx = 28 * math.cos(math.radians(78 - kd)) - 28 * math.cos(math.radians(78)); dz = 28 * math.sin(math.radians(78 - kd)) - 28 * math.sin(math.radians(78))
cmds = [ins(wip("thigh_inner"), "ThI"), ins(ROOT / "build/knee_stator_ring.sc", "Ring"), ins(wip("thigh_outer"), "ThO"),
        ins(wip("thigh_fork_plate"), "PlI"), ins(wip("thigh_fork_plate"), "PlO", [1, 0, 0, 0, 0, 1, 0, 39, 0, 0, 1, 0]),
        ins(ROOT / "build/rs02_envelope.sc", "KneeMotor", [1, 0, 0, 0, 0, 0, 1, 57.4, 0, -1, 0, 0]),
        ins(ROOT / "build/input_crank.sc", "Crank", roty(kd)),
        ins(ROOT / "build/pushrod.sc", "Rod", [1, 0, 0, dx, 0, 1, 0, 0, 0, 0, 1, dz]),
        ins(ROOT / "build/shin_inner.sc", "ShI", roty(kd, 0, kz)), ins(ROOT / "build/shin_outer.sc", "ShO", roty(kd, 0, kz)),
        ins(ROOT / "build/foot.sc", "Foot", roty(kd, 0, kz)), ins(ROOT / "build/shin_spine.sc", "Spine", roty(kd, 0, kz))]
js = H / "views" / f"{tag}.json"; js.parent.mkdir(exist_ok=True); js.write_text(json.dumps({"commands": cmds}))
sc = H / "views" / f"{tag}.sc"
r = subprocess.run([SC, "run", str(js), "--quiet", "--save", str(sc)], capture_output=True, text=True)
if r.returncode: print(r.stderr[-800:]); sys.exit(1)
cams = {"kout": '{"target":[-5,80,-140],"yaw":2.6,"pitch":0.2,"distance":300}',
        "kin": '{"target":[-5,60,-140],"yaw":0.55,"pitch":0.2,"distance":300}',
        "krear": '{"target":[-10,71,-140],"yaw":3.1416,"pitch":0.2,"distance":300}',
        "kside": '{"target":[0,71,-140],"yaw":-1.5708,"pitch":0.0,"distance":330}',
        "kinside": '{"target":[0,71,-140],"yaw":1.5708,"pitch":0.0,"distance":330}',
        "side": '{"target":[0,70,-140],"yaw":-1.5708,"pitch":0.0,"distance":560}',
        "out": '{"target":[0,80,-120],"yaw":-2.3,"pitch":0.3,"distance":560}',
        "in": '{"target":[0,60,-120],"yaw":-0.75,"pitch":0.3,"distance":560}'}
ps = []
for v in views:
    args = [SC, "snapshot", "--in", str(sc), "--out", str(H / "views" / f"{tag}_{v}.png"), "--no-grid", "--no-axes", "--width", str(W), "--height", str(int(W * 0.75)), "--camera", cams[v]]
    ps.append(subprocess.Popen(args, stdout=subprocess.DEVNULL))
    if len(ps) >= 3: ps.pop(0).wait()
[p.wait() for p in ps]
print("ok", sc)

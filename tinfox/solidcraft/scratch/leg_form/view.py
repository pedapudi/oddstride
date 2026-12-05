#!/usr/bin/env python3
"""Composite of the WIP leg parts in the leg frame (knee angle k), snapshots.
usage: view.py prefix knee_deg view[,view...]   views: out, in, side, rear, front, top, sec<z>"""
import json, subprocess, sys, pathlib, math
H = pathlib.Path(__file__).parent; ROOT = H.parents[1]; SC = str(ROOT / "bin/sc")
pre = sys.argv[1]; kd = float(sys.argv[2]); views = sys.argv[3].split(",")
hd = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
W = int(sys.argv[4]) if len(sys.argv) > 4 else 1000; Hh = int(W * 0.75)
P = {"knee_z": -170.0, "crank_r": 28.0, "crank_phase": 78.0}
def wip(n):
    p = H / "wip" / f"{n}.sc"
    return p if p.exists() else ROOT / "build" / f"{n}.sc"
ins = lambda path, name=None, m=None: {"command": "component.insert_design", "params": {k: v for k, v in [("path", str(path)), ("name", name), ("matrix", m)] if v is not None}}
def roty(a, cx=0.0, cz=0.0):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    # x' = x c + z s, z' = -x s + z c about (cx, cz)
    return [c, 0, s, cx - c * cx - s * cz, 0, 1, 0, 0, -s, 0, c, cz + s * cx - c * cz]
kz = P["knee_z"]; ph = math.radians(78)
dx = 28 * math.cos(math.radians(78 - kd)) - 28 * math.cos(ph); dz = 28 * math.sin(math.radians(78 - kd)) - 28 * math.sin(ph)
mot = [1, 0, 0, 0, 0, 0, 1, 57.4, 0, -1, 0, 0]
cmds = [ins(wip("thigh_inner")), ins(ROOT / "build/knee_stator_ring.sc"), ins(wip("thigh_outer")),
        ins(ROOT / "build/rs02_envelope.sc", "KneeMotor", mot),
        ins(ROOT / "build/input_crank.sc", None, roty(kd)),
        ins(ROOT / "build/pushrod.sc", None, [1, 0, 0, dx, 0, 1, 0, 0, 0, 0, 1, dz]),
        ins(wip("shin_inner"), None, roty(kd, 0, kz)), ins(wip("shin_outer"), None, roty(kd, 0, kz)), ins(wip("foot"), None, roty(kd, 0, kz))]
def mul(A, B):   # 3x4 row-major compose A*B
    a = [A[0:4], A[4:8], A[8:12], [0, 0, 0, 1]]; b = [B[0:4], B[4:8], B[8:12], [0, 0, 0, 1]]
    return [sum(a[i][k] * b[k][j] for k in range(4)) for i in range(3) for j in range(4)]
if hd:
    Hm = roty(hd)
    for c in cmds:
        p = c["params"]; p["matrix"] = mul(Hm, p.get("matrix", [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]))
js = H / "views" / f"{pre}.json"; js.parent.mkdir(exist_ok=True); js.write_text(json.dumps({"commands": cmds}))
sc = H / "views" / f"{pre}.sc"
r = subprocess.run([SC, "run", str(js), "--quiet", "--save", str(sc)], capture_output=True, text=True)
if r.returncode: print(r.stderr[-800:]); sys.exit(1)
cams = {"out": '{"target":[0,80,-120],"yaw":-2.3,"pitch":0.3,"distance":560}',
        "in": '{"target":[0,60,-120],"yaw":-0.75,"pitch":0.3,"distance":560}',
        "side": '{"target":[0,70,-140],"yaw":-1.5708,"pitch":0.0,"distance":560}',
        "rear": '{"target":[0,70,-120],"yaw":3.1416,"pitch":0.15,"distance":520}',
        "front": '{"target":[0,70,-120],"yaw":0.0,"pitch":0.15,"distance":520}'}
ps = []
for v in views:
    args = [SC, "snapshot", "--in", str(sc), "--out", str(H / "views" / f"{pre}_{v}.png"), "--no-grid", "--no-axes", "--width", str(W), "--height", str(Hh)]
    if v.startswith("sec"):   # section normal to z at the given depth, looking from below
        z = v[3:]; args += ["--section", f"z={z}", "--camera", '{"target":[0,70,%s],"yaw":-1.5708,"pitch":1.5,"distance":300}' % z]
    else:
        args += ["--camera", cams[v]]
    ps.append(subprocess.Popen(args, stdout=subprocess.DEVNULL))
[p.wait() for p in ps]
print("ok", sc)

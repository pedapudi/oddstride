#!/usr/bin/env python3
"""Insert the WIP leg parts (plus crank, pushrod, knee motor) in the leg frame, straight leg, and snapshot.
usage: wip_view.py prefix [knee_deg]"""
import json, subprocess, sys, pathlib, math
H = pathlib.Path(__file__).parent; ROOT = H.parents[1]; SC = str(ROOT / "bin/sc")
pre = sys.argv[1]; kd = float(sys.argv[2]) if len(sys.argv) > 2 else 0
P = json.loads((ROOT / "params.json").read_text())
ins = lambda path, name=None, m=None: {"command": "component.insert_design", "params": {k: v for k, v in [("path", str(path)), ("name", name), ("matrix", m)] if v is not None}}
kz = -170.0; a = math.radians(kd)
# rotation about +Y by kd at the knee: x' = x cos + z sin, z' = -x sin + z cos (about (0, kz))
c, s = math.cos(a), math.sin(a)
Rk = [c, 0, s, -s * kz, 0, 1, 0, 0, -s, 0, c, kz - c * kz]
mot = [1, 0, 0, 0, 0, 0, 1, 57.4, 0, -1, 0, 0]   # +Z -> +Y, face at y 57.4, body inboard
cmds = [ins(H / "wip/thigh_inner.sc"), ins(H / "wip/knee_stator_ring.sc"), ins(H / "wip/thigh_outer.sc"),
        ins(ROOT / "build/rs02_envelope.sc", "KneeMotor", mot), ins(ROOT / "build/input_crank.sc"),
        ins(H / "wip/shin_inner.sc", None, Rk), ins(H / "wip/shin_outer.sc", None, Rk), ins(H / "wip/foot.sc", None, Rk)]
js = H / f"{pre}.json"; js.write_text(json.dumps({"commands": cmds}))
sc = H / f"{pre}.sc"
r = subprocess.run([SC, "run", str(js), "--quiet", "--save", str(sc)], capture_output=True, text=True); print(r.stderr[-500:])
views = {"out": '{"target":[0,80,-140],"yaw":-2.45,"pitch":0.3,"distance":600}',
         "in": '{"target":[0,60,-140],"yaw":-0.7,"pitch":0.3,"distance":600}',
         "rear": '{"target":[0,70,-140],"yaw":1.9,"pitch":0.25,"distance":600}'}
ps = [subprocess.Popen([SC, "snapshot", "--in", str(sc), "--out", str(H / f"{pre}_{k}.png"), "--camera", v, "--no-grid", "--no-axes",
                        "--width", "1000", "--height", "750"], stdout=subprocess.DEVNULL) for k, v in views.items()]
[p.wait() for p in ps]

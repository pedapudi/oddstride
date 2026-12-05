#!/usr/bin/env python3
"""Thigh review renders in the leg frame from wip/ (falls back to build/): sculpt_thigh panels and knee close-ups.
usage: renders.py sculpt|knee"""
import json, subprocess, sys, pathlib, math
H = pathlib.Path(__file__).parent; ROOT = H.parents[1]; SC = str(ROOT / "bin/sc"); V = H / "views"; V.mkdir(exist_ok=True)
def wip(n):
    p = H / "wip" / f"{n}.sc"
    return p if p.exists() else ROOT / "build" / f"{n}.sc"
ins = lambda path, name=None, m=None: {"command": "component.insert_design", "params": {k: v for k, v in [("path", str(path)), ("name", name), ("matrix", m)] if v is not None}}
MOT = [1, 0, 0, 0, 0, 0, 1, 57.4, 0, -1, 0, 0]; PLO = [1, 0, 0, 0, 0, 1, 0, 39, 0, 0, 1, 0]
def comp(tag, cmds):
    js = V / f"{tag}.json"; js.write_text(json.dumps({"commands": cmds})); sc = V / f"{tag}.sc"
    r = subprocess.run([SC, "run", str(js), "--quiet", "--save", str(sc)], capture_output=True, text=True)
    if r.returncode: print(r.stderr[-600:]); sys.exit(1)
    return sc
def snaps(jobs, W=1000, Hh=1100):
    ps = []
    for sc, out, cam, extra in jobs:
        ps.append(subprocess.Popen([SC, "snapshot", "--in", str(sc), "--out", str(out), "--no-grid", "--no-axes", "--width", str(W),
                                    "--height", str(Hh), "--camera", cam] + extra, stdout=subprocess.DEVNULL))
        if len(ps) >= 3: ps.pop(0).wait()
    [p.wait() for p in ps]
cam = lambda t, yaw, pitch, d: json.dumps({"target": t, "yaw": yaw, "pitch": pitch, "distance": d})
if sys.argv[1] == "sculpt":
    closed = comp("sc_closed", [ins(wip("thigh_inner")), ins(wip("thigh_outer")), ins(wip("thigh_fork_plate")), ins(wip("thigh_fork_plate"), None, PLO)])
    inner = comp("sc_inner", [ins(wip("thigh_inner")), ins(ROOT / "build/knee_stator_ring.sc"), ins(ROOT / "build/rs02_envelope.sc", "KneeMotor", MOT),
                              ins(ROOT / "build/input_crank.sc"), ins(wip("thigh_fork_plate"))])
    outer = comp("sc_outer", [ins(wip("thigh_outer")), ins(wip("thigh_fork_plate"), None, PLO)])
    snaps([(closed, V / "sc1.png", cam([0, 60, -75], 2.55, 0.35, 470), []),
           (closed, V / "sc2.png", cam([0, 40, -75], 0.0, 0.05, 470), []),
           (inner, V / "sc3.png", cam([0, 40, -75], 3.1416, 0.15, 470), []),
           (outer, V / "sc4.png", cam([0, 80, -75], 0.25, 0.15, 470), []),
           (closed, V / "sc5.png", cam([-18, 71, -95], -1.5708, 1.45, 260), ["--section", "z=-95"]),
           (closed, V / "sc6.png", cam([-8, 71, -140], -1.5708, 1.45, 260), ["--section", "z=-140"])])
elif sys.argv[1] == "knee":
    kd = float(sys.argv[2]) if len(sys.argv) > 2 else -60.0; kz = -170.0
    def roty(a, cx=0.0, cz=0.0):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        return [c, 0, s, cx - c * cx - s * cz, 0, 1, 0, 0, -s, 0, c, cz + s * cx - c * cz]
    dx = 28 * math.cos(math.radians(78 - kd)) - 28 * math.cos(math.radians(78)); dz = 28 * math.sin(math.radians(78 - kd)) - 28 * math.sin(math.radians(78))
    leg = comp("knee_leg", [ins(wip("thigh_inner")), ins(ROOT / "build/knee_stator_ring.sc"), ins(wip("thigh_outer")),
                            ins(wip("thigh_fork_plate")), ins(wip("thigh_fork_plate"), None, PLO),
                            ins(ROOT / "build/rs02_envelope.sc", "KneeMotor", MOT), ins(ROOT / "build/input_crank.sc", None, roty(kd)),
                            ins(ROOT / "build/pushrod.sc", None, [1, 0, 0, dx, 0, 1, 0, 0, 0, 0, 1, dz]),
                            ins(ROOT / "build/shin_inner.sc", None, roty(kd, 0, kz)), ins(ROOT / "build/shin_outer.sc", None, roty(kd, 0, kz)),
                            ins(ROOT / "build/shin_spine.sc", None, roty(kd, 0, kz)), ins(ROOT / "build/foot.sc", None, roty(kd, 0, kz))])
    snaps([(leg, V / "ke_out.png", cam([-2, 80, -150], 2.75, 0.22, 230), []),
           (leg, V / "ke_in.png", cam([-2, 60, -150], 0.45, 0.22, 230), []),
           (leg, V / "ke_rear.png", cam([-10, 71, -140], -1.5708 + 3.1416, 0.25, 300), []),
           (leg, V / "ke_front.png", cam([0, 71, -130], 1.5708 + 3.1416 + 0.5, 0.25, 300), [])], 800, 800)

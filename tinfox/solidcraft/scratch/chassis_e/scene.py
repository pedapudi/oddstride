#!/usr/bin/env python3
"""Body-only scene of chassis E (fast loop): inserts the built E parts in place and snapshots one view.
  python3 scratch/chassis_e/scene.py [view ...]   views: iso side front top under  -> scratch/chassis_e/body_<view>.png"""
import json, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
B = ROOT / "build"
LAY = json.loads((ROOT / "frames" / "E.json").read_text())
CAM = {"iso": dict(target=[60, 0, 0], distance=1500, yaw=.68, pitch=.30, fov=.36),
       "studio": dict(target=[60, 0, -10], distance=1600, yaw=-.62, pitch=.42, fov=.36),
       "side": dict(target=[60, 0, 0], distance=12000, yaw=0, pitch=0, fov=.055),
       "front": dict(target=[60, 0, 0], distance=12000, yaw=-1.5707963, pitch=0, fov=.055),
       "top": dict(target=[60, 0, 0], distance=12000, yaw=0, pitch=1.5707963, fov=.055),
       "under": dict(target=[60, 0, 0], distance=1500, yaw=.68, pitch=-.55, fov=.36)}
def scene(skip=()):
    cmds = []
    for e in LAY["parts"]:
        if e["part"] in skip or e.get("name") in skip:
            continue
        p = {"path": str(B / f"{e['part']}.sc")}
        if e.get("name"): p["name"] = e["name"]
        if e.get("matrix"): p["matrix"] = e["matrix"]
        elif e.get("rot_z_deg") == 180: p["matrix"] = [-1, 0, 0, 0, 0, -1, 0, 0, 0, 0, 1, 0]
        cmds.append({"command": "component.insert_design", "params": p})
    return cmds
if __name__ == "__main__":
    views = sys.argv[1:] or ["iso"]
    out = ROOT / "scratch/chassis_e/body.sc"
    (ROOT / "scratch/chassis_e/body_scene.json").write_text(json.dumps({"commands": scene()}))
    r = subprocess.run([str(ROOT / "bin/sc"), "run", str(ROOT / "scratch/chassis_e/body_scene.json"), "--quiet", "--save", str(out)], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr[-2000:])
    for v in views:
        subprocess.run([str(ROOT / "bin/sc"), "snapshot", "--in", str(out), "--out", str(ROOT / f"scratch/chassis_e/body_{v}.png"),
                        "--camera", json.dumps(CAM[v]), "--no-grid", "--no-axes", "--quality", "coarse", "--width", "1200", "--height", "800"],
                       capture_output=True, text=True)
    print("ok")

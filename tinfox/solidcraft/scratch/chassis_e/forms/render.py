#!/usr/bin/env python3
"""Render the bare skin with the legs, packs and end frames of the E assembly (form review).

  python3 scratch/chassis_e/forms/render.py [tag] [views...]   -> forms/<tag>_<view>.png
Views: side, iso (three-quarter, chassis D camera), top, front, studio.
"""
import json, subprocess, sys, pathlib
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SC = str(ROOT / "bin" / "sc")
ASM = ROOT / "build/asm_lite_E_e/tinfox.sc"
HIDE = ["Deck", "Spine", "TunnelFront", "TunnelRear", "BoosterBracket", "Booster", "Lid", "TTrack", "TTrack (TrackLeft:2)", "Dock", "Brow", "Nose", "Belly", "BellyFan", "Pdn2Booster",
        "LogicSinkFan", "Core", "CoreCap", "CoreSink", "PDN2", "Logic", "LogicSink", "OrangePi", "BreakoutRear", "BreakoutFront", "L2",
        "StereoCamera", "Floor"]
CAM = {"side": dict(target=[40, 0, -80], distance=12000, yaw=0, pitch=0, fov=.058),
       "iso": dict(target=[-14, 0, -90], distance=2300, yaw=.68, pitch=.235, fov=.30),
       "top": dict(target=[40, 0, 0], distance=12000, yaw=0, pitch=1.5707963, fov=.058),
       "front": dict(target=[0, 0, -80], distance=12000, yaw=-1.5707963, pitch=0, fov=.058),
       "neck": dict(target=[260, 0, 30], distance=900, yaw=-.35, pitch=-.12, fov=.30),
       "rear": dict(target=[-180, 0, 40], distance=900, yaw=2.5, pitch=.35, fov=.30),
       "haunch": dict(target=[150, 0, 0], distance=1100, yaw=.55, pitch=.30, fov=.30),
       "q3front": dict(target=[60, 0, -20], distance=1900, yaw=-.70, pitch=.28, fov=.30),
       "q3rear": dict(target=[-60, 0, -20], distance=1900, yaw=2.45, pitch=.30, fov=.30),
       "studio": dict(target=[40, 0, -70], distance=2000, yaw=-.62, pitch=.52, fov=.30)}


def scene(tag, skin):
    cmds = [{"command": "browser.visibility", "params": {"items": HIDE, "visible": False}},
            {"command": "component.insert_design", "params": {"path": str(skin), "name": "Skin"}}]
    (HERE / f"{tag}_scene.json").write_text(json.dumps({"commands": cmds}))
    out = HERE / f"{tag}_scene.sc"
    r = subprocess.run([SC, "run", str(HERE / f"{tag}_scene.json"), "--in", str(ASM), "--quiet", "--save", str(out)],
                       capture_output=True, text=True, cwd=ROOT)
    if r.returncode:
        sys.exit(r.stderr[-2000:])
    return out


def snap(sc, tag, v):
    r = subprocess.run([SC, "snapshot", "--in", str(sc), "--out", str(HERE / f"{tag}_{v}.png"), "--camera", json.dumps(CAM[v]),
                        "--no-grid", "--no-axes", "--width", "1400", "--height", "900"], capture_output=True, text=True, cwd=ROOT)
    return v, r.returncode, r.stderr[-300:]


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "skin"
    views = sys.argv[2:] or ["side", "iso", "top", "front"]
    import os
    sc = scene(tag, HERE / os.environ.get("SKIN_SC", "skin.sc"))
    with ThreadPoolExecutor(4) as ex:
        for v, rc, err in ex.map(lambda v: snap(sc, tag, v), views):
            print(v, rc, err)

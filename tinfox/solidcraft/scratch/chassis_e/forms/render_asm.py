#!/usr/bin/env python3
"""Render the assembled chassis E (build/asm_lite_E_e/tinfox.sc) from the form-review cameras.
  python3 scratch/chassis_e/forms/render_asm.py OUTPREFIX views...   -> OUTPREFIX_<view>.png
"""
import json, subprocess, sys, pathlib
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render import CAM, SC, ROOT
ASM = ROOT / "build/asm_lite_E_e/tinfox.sc"
CAM = {**CAM, "under": dict(target=[0, 0, -60], distance=2000, yaw=-.62, pitch=-.45, fov=.30)}


def snap(out, v):
    r = subprocess.run([SC, "snapshot", "--in", str(ASM), "--out", f"{out}_{v}.png", "--camera", json.dumps(CAM[v]),
                        "--no-grid", "--no-axes", "--width", "1400", "--height", "900"], capture_output=True, text=True, cwd=ROOT)
    return v, r.returncode, r.stderr[-300:]


if __name__ == "__main__":
    out, views = sys.argv[1], sys.argv[2:]
    with ThreadPoolExecutor(4) as ex:
        for v, rc, err in ex.map(lambda v: snap(out, v), views):
            print(v, rc, err)

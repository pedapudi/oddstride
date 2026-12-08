#!/usr/bin/env python3
"""Look at the PDN2 unit in chassis E (build/asm_lite_E_e): views with the belly and lid hidden, and closed.
  python3 scratch/pdn2_bare_e/render_e.py  -> scratch/pdn2_bare_e/renders/e_*.png"""
import json, subprocess, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
SC, ASM, OUT = str(ROOT / "bin/sc"), ROOT / "build/asm_lite_E_pdnb/tinfox.sc", ROOT / "scratch/pdn2_bare_e/renders"
TMP = ROOT / "build/pdn2_bare_views"          # the hide scripts and scene files (build output, git-ignored)
TMP.mkdir(exist_ok=True)
OPEN = ["Lid", "TTrack", "TTrack (TrackLeft:2)", "Belly", "BellyFan", "Dock", "Brow", "Nose", "TunnelFront", "TunnelRear"]
LEGS = ["RollHousing", "RollRetainer", "RS06", "Carrier", "ThighInner", "ThighOuter", "Shin", "Crank", "Rod", "Pack", "RubberBase"]
VIEWS = {"open_side": (OPEN, dict(target=[-20, -50, 15], distance=600, yaw=0, pitch=.12, fov=.30)),
         "open_rear": (OPEN, dict(target=[-60, -50, 15], distance=520, yaw=-.75, pitch=.30, fov=.30)),
         "close_out": (OPEN, dict(target=[-10, -55, 30], distance=260, yaw=-.45, pitch=.25, fov=.30)),
         "close_in": (OPEN, dict(target=[-10, -50, 30], distance=260, yaw=3.6, pitch=.3, fov=.30)),
         "closed_side": (["Lid", "TTrack", "TTrack (TrackLeft:2)"], dict(target=[-20, -50, 15], distance=600, yaw=0, pitch=.12, fov=.30))}
for v, (hide, cam) in VIEWS.items():
    s = TMP / f"e_{v}.json"
    s.write_text(json.dumps({"commands": [{"command": "browser.visibility", "params": {"items": hide, "visible": False}}]}))
    sc = TMP / f"e_{v}.sc"
    subprocess.run([SC, "run", str(s), "--in", str(ASM), "--quiet", "--save", str(sc)], check=True, cwd=ROOT)
    subprocess.run([SC, "snapshot", "--in", str(sc), "--out", str(OUT / f"e_{v}.png"), "--camera", json.dumps(cam), "--no-grid",
                    "--no-axes", "--width", "1400", "--height", "900"], check=True, cwd=ROOT, capture_output=True)
    print(v)

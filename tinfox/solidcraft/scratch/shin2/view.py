#!/usr/bin/env python3
"""Composite of the two shin halves (leg frame, knee 0) and snapshots.
usage: view.py SUFFIX OUT.png CAMERA_JSON [W H] [extra snapshot args...]"""
import json, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]; H = ROOT / "scratch/shin2"
suf, out, cam = sys.argv[1], sys.argv[2], sys.argv[3]
W, Hh = (sys.argv[4], sys.argv[5]) if len(sys.argv) > 5 else ("1000", "700")
cmds = [{"command": "component.insert_design", "params": {"path": str(ROOT / "build" / f"shin_{p}{suf}.sc")}} for p in ("inner", "outer")]
js = H / "t_view.json"; js.write_text(json.dumps({"commands": cmds}))
sc = H / f"t_view{suf}.sc"
r = subprocess.run([str(ROOT / "bin/sc"), "run", str(js), "--quiet", "--save", str(sc)], capture_output=True, text=True)
if r.returncode: print(r.stderr[-800:]); sys.exit(1)
subprocess.run([str(ROOT / "bin/sc"), "snapshot", "--in", str(sc), "--out", out, "--no-grid", "--no-axes", "--width", W, "--height", Hh,
                "--camera", cam, "--quality", "fine"] + sys.argv[6:], check=True, stdout=subprocess.DEVNULL)
print("ok", out)

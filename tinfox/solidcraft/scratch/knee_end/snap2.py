#!/usr/bin/env python3
"""snap2.py SC OUTPNG W cam1 [cam2]: snapshots of an existing composite, side by side (cams: JSON strings or names in kview)."""
import sys, subprocess, json, pathlib
from PIL import Image
H = pathlib.Path(__file__).parent; SC = str(H.parents[1] / "bin/sc")
sc, out, W = sys.argv[1], sys.argv[2], int(sys.argv[3]); cams = sys.argv[4:]
ps, fs = [], []
for i, c in enumerate(cams):
    f = f"{out}.{i}.png"; fs.append(f)
    ps.append(subprocess.Popen([SC, "snapshot", "--in", sc, "--out", f, "--no-grid", "--no-axes", "--width", str(W), "--height", str(int(W * .75)), "--camera", c], stdout=subprocess.DEVNULL))
[p.wait() for p in ps]
ims = [Image.open(f) for f in fs]; c = Image.new("RGB", (sum(i.width for i in ims), ims[0].height), "white"); x = 0
for i in ims: c.paste(i, (x, 0)); x += i.width
c.save(out); [pathlib.Path(f).unlink() for f in fs]

#!/usr/bin/env python3
"""Gate images from the installed build/ parts (render.py composes the leg; this only adds cameras and layout)."""
import json, subprocess, sys, pathlib
from PIL import Image, ImageOps, ImageDraw
H = pathlib.Path(__file__).resolve().parent; ROOT = H.parents[1]; SC = str(ROOT / "bin/sc"); V = H / "views"; R = ROOT / "renders"
REF = ROOT / "scratch/knee_end/ref"
def pose(hip, kd, tag):
    subprocess.run([sys.executable, str(H / "render.py"), str(hip), str(kd), "--out", str(V / f"{tag}_pair.png")], check=True, stdout=subprocess.DEVNULL)
    (V / f"{tag}.sc").write_bytes((V / "leg.sc").read_bytes())
def snap(tag, cam, w=900, h=1000, extra=()):
    out = V / f"{tag}_{cam['yaw']:.2f}.png"
    subprocess.run([SC, "snapshot", "--in", str(V / f"{tag}.sc"), "--out", str(out), "--no-grid", "--no-axes", "--width", str(w),
                    "--height", str(h), "--camera", json.dumps(cam), *extra], check=True, stdout=subprocess.DEVNULL)
    return ImageOps.mirror(Image.open(out).convert("RGB"))
def strip(ims, labels, out, head):
    Hh = max(i.height for i in ims); W = sum(i.width for i in ims); c = Image.new("RGB", (W, Hh + 40), "white"); d = ImageDraw.Draw(c); x = 0
    d.text((8, 4), head, fill="black")
    for im, lb in zip(ims, labels):
        c.paste(im, (x, 40)); d.text((x + 8, 22), lb, fill="black"); x += im.width
    c.save(out); print(out)
side = {"target": [-20, 60, -120], "yaw": 3.1416, "pitch": 0.0, "distance": 560}
pose(30, -60, "nom")
ref = Image.open(REF / "leg_compare_side.png").convert("RGB").crop((447, 50, 1003, 795)); im = snap("nom", side)
ref = ref.resize((round(ref.width * im.height / ref.height), im.height))
strip([im, ref], ["this build (build/ parts), hip 30 / knee -60, outboard side, mirrored", "Fusion v46 side reference"],
      R / "leg_compare_side.png", "Tinfox FL leg: new layout generator (scratch/leg_layout/leg_layout.py)")
st = snap("nom", {"target": [-10, 60, -110], "yaw": 2.45, "pitch": 0.3, "distance": 600})
sref = Image.open(REF / "leg_compare_studio.png").convert("RGB").crop((893, 60, 1600, 1222)); sref = sref.resize((round(sref.width * st.height / sref.height), st.height))
strip([st, sref], ["this build, hip 30 / knee -60, three-quarter, mirrored", "studio-reference.png crop"], R / "leg_compare_studio.png",
      "Tinfox FL leg: studio view")
ims = []
for hip, kd in ((30, -48), (30, -102), (30, -156), (-10, -48), (60, -156)):
    pose(hip, kd, "sw"); ims.append(snap("sw", {"target": [0, 60, -120], "yaw": 3.1416, "pitch": 0.0, "distance": 620}, 560, 760))
strip(ims, ["hip 30 / knee -48", "hip 30 / knee -102", "hip 30 / knee -156", "hip -10 / knee -48", "hip 60 / knee -156"],
      R / "leg_compare_swing.png", "Tinfox FL leg at the ends of knee travel and hip swing (outboard, mirrored)")
pose(0, -102, "kn")
kn = [snap("kn", {"target": [0, 80, -165], "yaw": 2.6, "pitch": 0.25, "distance": 230}, 800, 800),
      snap("kn", {"target": [0, 60, -165], "yaw": 0.55, "pitch": 0.25, "distance": 230}, 800, 800)]
strip(kn, ["knee -102, outboard three-quarter", "knee -102, inboard three-quarter"], R / "knee_end.png", "Tinfox thigh knee end")

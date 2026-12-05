#!/usr/bin/env python3
"""Loop render: the FL leg (wip parts where present, else build/) at a hip / knee pose, outboard side view, mirrored and
set beside the Fusion side reference crop. usage: render.py [hip_deg knee_deg] [--out PNG] [--studio]"""
import json, math, subprocess, sys, pathlib
from PIL import Image, ImageOps
H = pathlib.Path(__file__).resolve().parent; ROOT = H.parents[1]; SC = str(ROOT / "bin/sc"); V = H / "views"; V.mkdir(exist_ok=True)
REF = ROOT / "scratch/knee_end/ref"
args = [a for a in sys.argv[1:] if not a.startswith("--")]
hip, kd = (float(args[0]), float(args[1])) if len(args) >= 2 else (30.0, -60.0)
out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else str(V / "loop.png")
def part(n):
    w = H / "wip" / f"{n}.sc"
    return str(w if w.exists() else ROOT / "build" / f"{n}.sc")
def roty(a, cx=0.0, cz=0.0):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [[c, 0, s, cx - c * cx - s * cz], [0, 1, 0, 0], [-s, 0, c, cz + s * cx - c * cz]]
def mul(A, B):
    A4 = A + [[0, 0, 0, 1]]; B4 = B + [[0, 0, 0, 1]]
    return [[sum(A4[i][k] * B4[k][j] for k in range(4)) for j in range(4)] for i in range(3)]
flat = lambda M: [v for r in M for v in r]
I = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]]
HIP = roty(hip); KN = mul(HIP, roty(kd, 0, -170))
MOT = [[1, 0, 0, 0], [0, 0, 1, 57.4], [0, -1, 0, 0]]; PLO = [[1, 0, 0, 0], [0, 1, 0, 39], [0, 0, 1, 0]]
a0, a1 = math.radians(78), math.radians(78 - kd)
ROD = [[1, 0, 0, 28 * (math.cos(a1) - math.cos(a0))], [0, 1, 0, 0], [0, 0, 1, 28 * (math.sin(a1) - math.sin(a0))]]
items = [("thigh_inner", HIP), ("thigh_outer", HIP), ("thigh_fork_plate", HIP), ("thigh_fork_plate", mul(HIP, PLO)),
         ("knee_stator_ring", HIP), ("rs02_envelope", mul(HIP, MOT)), ("input_crank", mul(HIP, roty(kd))),
         ("pushrod", mul(HIP, ROD)), ("shin_inner", KN), ("shin_outer", KN), ("shin_spine", KN), ("foot", KN)]
cmds = [{"command": "component.insert_design", "params": {"path": part(n), "matrix": flat(M)}} for n, M in items]
js = V / "leg.json"; js.write_text(json.dumps({"commands": cmds})); sc = V / "leg.sc"
r = subprocess.run([SC, "run", str(js), "--quiet", "--save", str(sc)], capture_output=True, text=True)
if r.returncode: print(r.stderr[-800:]); sys.exit(1)
cam = {"target": [-20, 60, -120], "yaw": 3.1416, "pitch": 0.0, "distance": 560} if "--studio" not in sys.argv else \
      {"target": [-10, 60, -110], "yaw": 2.45, "pitch": 0.3, "distance": 600}
png = V / "leg_raw.png"
subprocess.run([SC, "snapshot", "--in", str(sc), "--out", str(png), "--no-grid", "--no-axes", "--width", "900", "--height", "1000",
                "--camera", json.dumps(cam)], stdout=subprocess.DEVNULL, check=True)
im = ImageOps.mirror(Image.open(png).convert("RGB"))
ref = Image.open(REF / "leg_compare_side.png").convert("RGB").crop((447, 50, 1003, 795))
s = im.height / ref.height; ref = ref.resize((round(ref.width * s), im.height))
c = Image.new("RGB", (im.width + ref.width, im.height), "white"); c.paste(im, (0, 0)); c.paste(ref, (im.width, 0)); c.save(out)
print(out)

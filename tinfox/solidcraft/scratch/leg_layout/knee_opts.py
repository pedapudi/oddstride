#!/usr/bin/env python3
"""renders/knee_options.png: A = installed leg (build/), B = narrowed rear knee slot (wip/thigh_*_slot.sc, option B)
with the visible linkage in graphite. Pose hip 30 / knee -60; images mirrored like the other leg renders.
usage: knee_opts.py [--probe YAW PITCH]"""
import json, math, subprocess, sys, pathlib
from PIL import Image, ImageOps, ImageDraw
H = pathlib.Path(__file__).resolve().parent; ROOT = H.parents[1]; SC = str(ROOT / "bin/sc"); V = H / "views"; B = ROOT / "build"
KZ, CR, PH = -170.0, 28.0, 78.0
def roty(a, cx=0.0, cz=0.0):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [[c, 0, s, cx - c * cx - s * cz], [0, 1, 0, 0], [-s, 0, c, cz + s * cx - c * cz]]
def mul(A, Bm):
    A4 = A + [[0, 0, 0, 1]]; B4 = Bm + [[0, 0, 0, 1]]
    return [[sum(A4[i][k] * B4[k][j] for k in range(4)) for j in range(4)] for i in range(3)]
T = lambda x, y, z: [[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, z]]
def comp(tag, thigh, hip=30.0, kd=-60.0):
    Hp = roty(hip); sh = mul(Hp, roty(kd, 0, KZ)); a0, a1 = math.radians(PH), math.radians(PH - kd)
    rod = mul(Hp, T(CR * (math.cos(a1) - math.cos(a0)), 0, CR * (math.sin(a1) - math.sin(a0))))
    items = [(thigh("thigh_inner"), Hp), (thigh("thigh_outer"), Hp), (B / "thigh_fork_plate.sc", Hp), (B / "thigh_fork_plate.sc", mul(Hp, T(0, 39, 0))),
             (B / "knee_stock.sc", Hp), (B / "knee_stator_ring.sc", Hp), (B / "rs02_envelope.sc", mul(Hp, [[1, 0, 0, 0], [0, 0, 1, 57.4], [0, -1, 0, 0]])),
             (B / "input_crank.sc", mul(Hp, roty(kd))), (B / "pivot_sleeve.sc", mul(Hp, roty(kd))), (B / "pushrod.sc", rod),
             (B / "shin_inner.sc", sh), (B / "shin_outer.sc", sh), (B / "shin_spine.sc", sh), (B / "foot.sc", sh),
             (B / "pivot_sleeve.sc", mul(sh, T(0, 0, KZ)))]
    cmds = [{"command": "component.insert_design", "params": {"path": str(p), "matrix": [v for r in M for v in r]}} for p, M in items]
    js = V / f"ko_{tag}.json"; js.write_text(json.dumps({"commands": cmds})); sc = V / f"ko_{tag}.sc"
    subprocess.run([SC, "run", str(js), "--quiet", "--save", str(sc)], check=True); return sc
GRAPHITE = [f"{n}:color=#2b2d2f" for n in ("Pushrod", "InputCrank", "PivotSleeve", "ThighForkPlate", "KneeAxleSleeve", "KneeSpacer")]
knee = [-85.0, 75.0, -147.2]
VIEWS = [("(i) rear three-quarter", {"target": knee, "yaw": 4.0, "pitch": 0.35, "distance": 300}),
         ("(ii) studio three-quarter", {"target": [-10, 60, -110], "yaw": 2.45, "pitch": 0.3, "distance": 600}),
         ("(iii) knee, close side", {"target": [-80, 75, -150], "yaw": 3.1416, "pitch": 0.0, "distance": 170})]
def snap(sc, cam, out, extra, w=760, h=760):
    subprocess.run([SC, "snapshot", "--in", str(sc), "--out", str(out), "--no-grid", "--no-axes", "--width", str(w), "--height", str(h),
                    "--camera", json.dumps(cam)] + sum((["--body", b] for b in extra), []), check=True, stdout=subprocess.DEVNULL)
    return ImageOps.mirror(Image.open(out).convert("RGB"))
if "--probe" in sys.argv:
    i = sys.argv.index("--probe"); sc = V / "ko_A.sc"
    cam = dict(VIEWS[0][1], yaw=float(sys.argv[i + 1]), pitch=float(sys.argv[i + 2]))
    snap(sc, cam, V / "probe.png", []).save(V / "probe.png"); sys.exit()
A = comp("A", lambda n: B / f"{n}.sc"); Bsc = comp("B", lambda n: H / "wip" / f"{n}_slot.sc")
cols = [("A  as built", A, []), ("B  slot narrowed to rod + horn sweep + 1.2; linkage graphite #2b2d2f", Bsc, GRAPHITE)]
W, Hh, top, side = 760, 760, 30, 0
c = Image.new("RGB", (2 * W, len(VIEWS) * (Hh + top) + 30), "white"); d = ImageDraw.Draw(c)
d.text((8, 8), "Tinfox FL knee options, hip 30 / knee -60 (outboard images mirrored to match the leg renders)", fill="black")
for r, (rn, cam) in enumerate(VIEWS):
    for k, (cn, sc, ex) in enumerate(cols):
        im = snap(sc, cam, V / f"ko_{r}{k}.png", ex, W, Hh); y = 30 + r * (Hh + top)
        c.paste(im, (k * W, y + top)); d.text((k * W + 8, y + 8), f"{cn.split()[0]} / {rn}: {' '.join(cn.split()[1:])}", fill="black")
out = ROOT / "renders/knee_options.png"; c.save(out); print(out)

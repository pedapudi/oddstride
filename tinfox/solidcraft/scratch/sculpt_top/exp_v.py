"""Elliptical shoulder: build Z-compressed (factor 1/k), circular round R, then solid.scale Z by k about the seat."""
from lab import *
import sys, math
stage = sys.argv[1]
V = dict(top=113.0, cry=820.0, crx=1600.0, cx=32.0, r=22.0, k=2.0, x1=110.0, rf=48.0, rr=48.0, lean=1.5)
V.update(json.loads(sys.argv[2]) if len(sys.argv) > 2 else {})
k = V['k']
pars = [P("en_x0","-145 mm"),P("en_x1",f"{V['x1']} mm"),P("en_hy","97 mm"),P("en_z0","deck_z + sheet_t"),
        P("en_top",f"{V['top']} mm"),P("en_rf",f"{V['rf']} mm"),P("en_rr",f"{V['rr']} mm"),P("en_k",f"{k}",unit=""),
        P("en_sr",f"{V['r']} mm"),P("en_lean",f"{V['lean']} deg"),P("en_wall","3 mm"),
        P("en_cry",f"{V['cry']} mm"),P("en_crx",f"{V['crx']} mm"),P("en_cx",f"{V['cx']} mm"),P("en_tw","130 mm"),
        P("en_ht","(en_top - en_z0) / en_k"), P("en_leanc","atan(en_k * tan(en_lean))")]
def outline(name, z, x0, x1, hy, rf, rr):
    return [C("sketch.create", plane="XY", offset=z, name=name),
     C("sketch.line", points=[[f"{x0} + {rr}", f"-{hy}"], [f"{x1} - {rf}", f"-{hy}"]]),
     C("sketch.arc.center_point", center=[f"{x1} - {rf}", f"-{hy} + {rf}"], start="l1.end", end=[x1, f"-{hy} + {rf}"], clockwise=False),
     C("sketch.line", points=["a1.end", [x1, f"{hy} - {rf}"]]),
     C("sketch.arc.center_point", center=[f"{x1} - {rf}", f"{hy} - {rf}"], start="l2.end", end=[f"{x1} - {rf}", hy], clockwise=False),
     C("sketch.line", points=["a2.end", [f"{x0} + {rr}", hy]]),
     C("sketch.arc.center_point", center=[f"{x0} + {rr}", f"{hy} - {rr}"], start="l3.end", end=[x0, f"{hy} - {rr}"], clockwise=False),
     C("sketch.line", points=["a3.end", [x0, f"-{hy} + {rr}"]]),
     C("sketch.arc.center_point", center=[f"{x0} + {rr}", f"-{hy} + {rr}"], start="l4.end", end="l1.start", clockwise=False),
     C("sketch.finish")]
cm = pars + outline("CoverOutline", "en_z0", "en_x0", "en_x1", "en_hy", "en_rf", "en_rr")
cm += [C("solid.extrude", distance="en_ht + 2 mm", taper="-en_leanc", operation="new", body_name="Enclosure", name="CoverBlock")]
# crown torus in compressed space: radii k*R so the scaled sag matches R
zc = "en_z0 + en_ht"
zt = f"{zc} - en_k*en_cry + sqrt((en_k*en_cry)^2 - en_tw^2)"
cm += [C("sketch.create", plane="YZ", offset="en_cx", name="CrownArc"),
       C("sketch.arc.center_point", center=[0, f"{zc} - en_k*en_cry"], start=["-en_tw", zt], end=["en_tw", zt], clockwise=True),
       C("sketch.line", points=["a1.end", ["en_tw", "0 mm"], ["-en_tw", "0 mm"], "a1.start"]),
       C("sketch.finish"),
       C("solid.revolve", sketch="CrownArc", axis={"origin": ["en_cx", 0, f"{zc} - en_k*en_crx"], "dir": [0, 1, 0]},
         angle="20 deg", direction="symmetric", operation="new", body_name="CrownTool", name="CrownTorus"),
       C("solid.combine", target="Enclosure", tools=["CrownTool"], operation="intersect", name="Crown")]
Z0 = 52.425; HT = (V['top'] - Z0) / k; TC = math.tan(math.atan(k * math.tan(math.radians(V['lean']))))
def ztor(x, y):
    R1, R2 = k * V['cry'], k * V['crx']
    r = R2 - R1 + math.sqrt(R1**2 - y*y)
    return Z0 + HT - R2 + math.sqrt(r*r - (x - V['cx'])**2)
yw = 97 - (ztor(V['cx'], 95) - Z0) * TC
if stage in ("fillet", "scale", "shell"):
    cm += [C("solid.fillet", edges=[[V['cx'], yw, ztor(V['cx'], yw)]], radius="en_sr", body="Enclosure", name="ShoulderRound")]
if stage in ("scale", "shell"):
    cm += [C("solid.scale", bodies=["Enclosure"], factors=[1, 1, "en_k"], origin=[0, 0, 0], name="Stretch"),
           C("solid.move", bodies=["Enclosure"], translate=[0, 0, "-(en_k - 1) * en_z0"], name="StretchDrop")]
if stage == "shell":
    cm += [C("solid.shell", faces=[[0, 0, Z0]], thickness="en_wall", body="Enclosure", name="CoverShell")]
ok, out, dt, r = run(cm, save=f"v_{stage}.sc", name=f"x_v_{stage}")
if ok:
    print(json.dumps(summ(measure(f"v_{stage}.sc"))))
    print([(t['command'], round(t['ms'])) for t in out.get('timings', []) if t['ms'] > 30], out.get('total_ms'))

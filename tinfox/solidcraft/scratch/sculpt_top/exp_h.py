"""Owner method (1): loft through arch sections along X, plan-trim, end rounds, inner loft cut."""
from lab import *
import sys, math
stage = sys.argv[1]
Z0 = 52.425; HY = 100.0; LEAN = math.tan(math.radians(1.5))
def arch(x, zc, zw, w_off=0.0, p=3.5, n=14):
    """closed YZ profile at plane X=x: seat line, leaning walls to zw, superellipse arch to zc."""
    W = HY - (zw - Z0) * LEAN - w_off
    pts = []
    for i in range(n + 1):
        t = math.pi / 2 * (1 - i / n)               # y from W to 0 via angle param
        y = W * math.cos(t) ** (2 / p); z = zw + (zc - zw) * math.sin(t) ** (2 / p)
        pts.append((y, z))
    right = [(y, z) for y, z in pts]                 # from (W, zw) to (0, zc)
    arc_pts = right + [(-y, z) for y, z in reversed(right[:-1])]
    zb = Z0 - 1 - (0 if w_off == 0 else 0)
    wb = HY - w_off + 1 * LEAN
    cm = [C("sketch.create", plane="YZ", offset=f"{x} mm", name=f"A{'I' if w_off else 'O'}{int(x+200)}"),
          C("sketch.spline.fit_point", points=[[round(a, 3), round(b, 3)] for a, b in arc_pts]),
          C("sketch.line", points=[[-arc_pts[-1][0], arc_pts[-1][1]] if False else [round(arc_pts[-1][0],3), round(arc_pts[-1][1],3)], [-wb, zb], [wb, zb], [round(arc_pts[0][0],3), round(arc_pts[0][1],3)]]),
          C("sketch.finish")]
    return cm, f"A{'I' if w_off else 'O'}{int(x+200)}"
secs = [(-152, 100, 76), (-125, 109, 80), (-70, 112, 80), (-10, 113, 80), (60, 113, 80), (113, 104, 78)]
cm = []; names = []
for x, zc, zw in secs:
    c, n = arch(x, zc, zw); cm += c; names.append(n)
cm += [C("solid.loft", sections=[{"sketch": n} for n in names], operation="new", body_name="Enclosure", name="CrownLoft")]
def outline(name, z, x0, x1, hy, rf, rr):
    return [C("sketch.create", plane="XY", offset=z, name=name),
     C("sketch.line", points=[[x0 + rr, -hy], [x1 - rf, -hy]]),
     C("sketch.arc.center_point", center=[x1 - rf, -hy + rf], start="l1.end", end=[x1, -hy + rf], clockwise=False),
     C("sketch.line", points=["a1.end", [x1, hy - rf]]),
     C("sketch.arc.center_point", center=[x1 - rf, hy - rf], start="l2.end", end=[x1 - rf, hy], clockwise=False),
     C("sketch.line", points=["a2.end", [x0 + rr, hy]]),
     C("sketch.arc.center_point", center=[x0 + rr, hy - rr], start="l3.end", end=[x0, hy - rr], clockwise=False),
     C("sketch.line", points=["a3.end", [x0, -hy + rr]]),
     C("sketch.arc.center_point", center=[x0 + rr, -hy + rr], start="l4.end", end="l1.start", clockwise=False),
     C("sketch.finish")]
if stage in ("trim", "fillet", "hollow"):
    cm += outline("Plan", Z0, -145, 106.5, 97, 40, 36)
    cm += [C("solid.extrude", distance=70, taper="-1.5 deg", operation="intersect", targets=["Enclosure"], name="PlanTrim")]
if stage in ("fillet", "hollow"):
    import sys as _s
    pick=json.loads(_s.argv[2]) if len(_s.argv)>2 else [[106.5-0.5,0,104]]
    cm += [C("solid.fillet", edges=pick, radius=25, name="EndRound")]
ok, out, dt, r = run(cm, save=f"h1_{stage}.sc", name=f"x_h1_{stage}", with_shared=False)
if ok:
    print(json.dumps(summ(measure(f"h1_{stage}.sc"))))
    print([(t['command'], round(t['ms'])) for t in out.get('timings', []) if t['ms'] > 30], out.get('total_ms'))

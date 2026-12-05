import json, math
def se(a, b, n, k):   # quadrant superellipse points, k samples from angle 0..90 (excl 90)
    out = []
    for i in range(k):
        t = (math.pi / 2) * i / k
        c, s = math.cos(t), math.sin(t)
        out.append((a * abs(c) ** (2 / n), b * abs(s) ** (2 / n)))
    return out
def _q(a, b, n, m=400):
    pts = [(a * math.cos(t) ** (2 / n), b * math.sin(t) ** (2 / n)) for t in [math.pi / 2 * i / m for i in range(m + 1)]]
    L = [0]
    for i in range(1, len(pts)): L.append(L[-1] + math.dist(pts[i], pts[i - 1]))
    return pts, L
def quad(a, b, n, k):
    pts, L = _q(a, b, n); out = []; j = 0
    for i in range(k):
        s = L[-1] * i / k
        while L[j + 1] < s: j += 1
        f = (s - L[j]) / (L[j + 1] - L[j]); out.append((pts[j][0] + f * (pts[j + 1][0] - pts[j][0]), pts[j][1] + f * (pts[j + 1][1] - pts[j][1])))
    return out
def section(xf, xr, yin, yout, ry, nu, nd, k=6):
    xc = (xf + xr) / 2; af = xf - xc; ar = xc - xr; bu = yout - ry; bd = ry - yin
    pts = []
    for q, (a, b, n, sx, sy) in enumerate([(af, bu, nu, 1, 1), (ar, bu, nu, -1, 1), (ar, bd, nd, -1, -1), (af, bd, nd, 1, -1)]):
        qp = quad(a, b, n, k)
        if q % 2 == 1: qp = [(p[1], p[0]) for p in quad(b, a, n, k)]
        # q0: from +x axis toward +y ; q1: from +y axis toward -x ; ...
        for x, y in qp:
            pts.append((xc + sx * x, ry + sy * y))
    return pts
ST = [(0, 44, -44, 98), (-20, 44, -44.6, 97.9), (-40, 38.5, -46, 97.8), (-60, 24, -47.3, 97.6), (-80, 8.5, -45.5, 97.4),
      (-100, -0.5, -41, 97.3), (-120, -1, -35, 97.2), (-140, 7.5, -28, 97.1), (-150, 14.5, -24.5, 97.05), (-160, 19.5, -21.8, 97.0), (-170, 21, -21, 97)]
cmds = []
secs = []
for i, (z, xf, xr, yo) in enumerate(ST):
    p = section(xf, xr, 46, yo, 61.5, 4.0, 3.0)
    cmds += [{"command": "sketch.create", "params": {"plane": "XY", "offset": f"{z} mm", "name": f"S{i}"}},
             {"command": "sketch.spline.fit_point", "params": {"points": [[round(x, 3), round(y, 3)] for x, y in p], "periodic": True}},
             {"command": "sketch.finish", "params": {}}]
    secs.append({"sketch": f"S{i}"})
for nm, idx in (("RailF", 1), ("RailR", 2)):
    cmds += [{"command": "sketch.create", "params": {"plane": "XZ", "offset": "61.5 mm", "name": nm}},
             {"command": "sketch.spline.fit_point", "params": {"points": [[s[idx], -s[0]] for s in ST]}},
             {"command": "sketch.finish", "params": {}}]
import sys
mode = sys.argv[1]
lp = {"sections": secs, "operation": "new", "body_name": "Limb", "name": "LimbLoft"}
if mode == "rails":
    lp["rails"] = [{"sketch": "RailF", "curves": ["s1"]}, {"sketch": "RailR", "curves": ["s1"]}]; lp["rail_fit"] = "stretch"
cmds.append({"command": "solid.loft", "params": lp})
json.dump({"commands": cmds}, open(f"t2_{mode}.json", "w"))

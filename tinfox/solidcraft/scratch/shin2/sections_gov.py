#!/usr/bin/env python3
"""Governing-case version. Section properties and bending stresses of the assembled shin (both halves as one section) along z.
usage: sections.py INNER.stl OUTER.stl [z0 z1 step]
Loads (factored x2), applied at Z_C = the foot centre (z -318, as the thigh check) or, with env ZC=-340, at the ground
contact: lateral 2 x 300 N along y; sagittal: knee moment 2 x 1.03 kN x 28 mm (rod force at the full rocker radius,
an upper bound: the parallelogram gives 17 N m at the knee) reacted by a foot force normal to the shin,
F = M / (knee_z - Z_C), so M_sag(z) = F (z - Z_C).
Ixx: about the x axis through the centroid (lateral bending, stress varies with y);
Iyy: about the y axis (sagittal bending, stress varies with x)."""
import sys, numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
halves = [trimesh.load(sys.argv[1]), trimesh.load(sys.argv[2])]
m = trimesh.util.concatenate(halves)
from shapely.ops import polygonize
from shapely.geometry import MultiLineString
z0, z1, st = (float(v) for v in sys.argv[3:6]) if len(sys.argv) > 5 else (-175.0, -287.0, 1.0)
import os
ALLOW, YIELD, Z_KNEE, INCL = 15.0, 276.0, -170.0, np.radians(30.0)
M_K = 2 * 1030.0 * 28.0   # N mm, knee moment upper bound (2 x 1.03 kN x 28 mm)
# (name, F_lat, N_normal, use_knee_term). Sagittal foot force perpendicular to shin = max(N sin30, M_K/(knee-Zc)) when
# use_knee_term (governing/abuse: knee bound exceeds the normal-load component), else N sin30 only (standing).
CASES = [("gov", 300.0, 500.0, True), ("stand", 0.0, 42.0, False), ("abuse", 600.0, 0.0, True)]
def rows_for(secs, Z_C, F_LAT, N, knee):
    Fn = N * np.sin(INCL); Fk = M_K / (Z_KNEE - Z_C) if knee else 0.0
    F_SAG = max(Fn, Fk); which = "knee-moment bound" if Fk >= Fn else "normal-load component"
    Ax = N * np.cos(INCL)
    out = []
    for z, A, Ixx, Iyy, cy, cx in secs:
        Ml = F_LAT * (z - Z_C); Ms = F_SAG * (z - Z_C)
        sl = Ml * cy / Ixx; ss = Ms * cx / Iyy; sa = Ax / A
        out.append((z, A, Ixx, Iyy, cy, cx, Ml / 1e3, sl, Ms / 1e3, ss, sa, sl + ss + sa))
    return out, F_SAG, Fn, Fk, which, Ax
def ring_moments(c):
    x, y = np.asarray(c)[:, 0], np.asarray(c)[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1); cr = x * y1 - x1 * y
    A = cr.sum() / 2; Sx = ((x + x1) * cr).sum() / 6; Sy = ((y + y1) * cr).sum() / 6
    Ixx = ((y * y + y * y1 + y1 * y1) * cr).sum() / 12; Iyy = ((x * x + x * x1 + x1 * x1) * cr).sum() / 12
    return np.array([A, Sx, Sy, Ixx, Iyy])
def props(P):
    tot = np.zeros(5)
    for g in (P.geoms if isinstance(P, MultiPolygon) else [P]):
        g = g.buffer(0)
        from shapely.geometry.polygon import orient
        g = orient(g, 1.0)
        tot += ring_moments(g.exterior.coords) + sum(ring_moments(r.coords) for r in g.interiors)
    A, Sx, Sy, Ixx, Iyy = tot
    xc, yc = Sx / A, Sy / A
    Ixx -= A * yc * yc; Iyy -= A * xc * xc
    xs, ys = np.array(P.exterior.coords if not isinstance(P, MultiPolygon) else np.vstack([g.exterior.coords for g in P.geoms])).T
    return A, xc, yc, Ixx, Iyy, np.abs(ys - yc).max(), np.abs(xs - xc).max()
secs = []
for z in np.arange(z0, z1 - 1e-9, -st):
    parts = []
    for h in halves:
        sec = h.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if sec is None: continue
        T = np.eye(4); T[2, 3] = -z
        p2, _ = sec.to_2D(to_2D=T)
        parts += [g.buffer(0) for g in p2.polygons_full]
    if not parts: continue
    P = unary_union([g.buffer(0.02) for g in parts]).buffer(-0.02)
    A, xc, yc, Ixx, Iyy, cy, cx = props(P)
    secs.append((z, A, Ixx, Iyy, cy, cx))
def feat(z):
    if -233 >= z >= -267.75: return "channel"
    if abs(z + 207) <= 6: return "clamp CB z-207"
    if abs(z + 275) <= 6: return "clamp CB z-275"
    return "blade/other"
summ = []
for cname, FL, N, knee in CASES:
  for Z_C in (-318.0, -340.0):
    rows, F_SAG, Fn, Fk, which, Ax = rows_for(secs, Z_C, FL, N, knee)
    R = np.array(rows); L = []
    L.append(f"case {cname}: F_lat {FL:.0f} N, N {N:.0f} N, load z {Z_C:.0f}; axial N cos30 = {Ax:.0f} N; F_sag(normal sin30) {Fn:.0f} N, F_sag(knee bound {M_K/1e3:.1f} N m) {Fk:.0f} N -> used {F_SAG:.0f} N ({which})")
    L.append("    z     A mm2    Ixx mm4    Iyy mm4   cy    cx   M_lat Nm  s_lat  M_sag Nm  s_sag  s_ax  s_comb (MPa)")
    for r in rows: L.append("{:6.1f} {:8.0f} {:10.0f} {:10.0f} {:5.1f} {:5.1f}  {:6.1f} {:6.2f}  {:6.1f} {:6.2f} {:5.2f} {:6.2f}".format(*r))
    i = R[:, 11].argmax(); pk = R[i]
    L.append(f"max combined {pk[11]:.2f} MPa at z {pk[0]:.1f} ({feat(pk[0])}); margin vs {ALLOW:.0f}: {ALLOW-pk[11]:+.2f} MPa; ratio {pk[11]/ALLOW:.2f}; {pk[11]/YIELD*100:.1f}% of 6061-T6 yield")
    bands = []; cur = None
    for r in rows:
        if r[11] > ALLOW:
            if cur is None: cur = [r[0], r[0], r[11], r[0]]
            else:
                cur[1] = r[0]
                if r[11] > cur[2]: cur[2], cur[3] = r[11], r[0]
        elif cur: bands.append(cur); cur = None
    if cur: bands.append(cur)
    for b in bands: L.append(f"band >{ALLOW:.0f} MPa: z {b[0]:.0f} .. {b[1]:.0f}, peak {b[2]:.1f} at z {b[3]:.0f} ({feat(b[3])}), {b[2]-ALLOW:.1f} MPa over, {b[2]/YIELD*100:.1f}% yield")
    if not bands: L.append("no station exceeds allowable")
    open(f"scratch/shin2/sections_gov_{cname}_{int(-Z_C)}.txt", "w").write("\n".join(L) + "\n")
    print("\n".join(L[0:1] + L[-1 - len(bands) - 0:]) if bands else "\n".join([L[0], L[-2], L[-1]]))

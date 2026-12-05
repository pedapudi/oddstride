#!/usr/bin/env python3
"""Section properties and bending stresses of the assembled shin (both halves as one section) along z.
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
F_LAT, Z_C = 600.0, float(os.environ.get('ZC', -318))
M_K = 2 * 1030.0 * 28.0; F_SAG = M_K / (-170.0 - Z_C)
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
rows = []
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
    Ml = F_LAT * (z - Z_C); Ms = F_SAG * (z - Z_C)
    sl = Ml * cy / Ixx; ss = Ms * cx / Iyy
    rows.append((z, A, Ixx, Iyy, cy, cx, Ml / 1e3, sl, Ms / 1e3, ss, sl + ss))
print(f"F_lat {F_LAT:.0f} N at z {Z_C}; M_knee(x2) {M_K/1e3:.1f} N m -> F_sag {F_SAG:.0f} N at z {Z_C}")
print("    z     A mm2    Ixx mm4    Iyy mm4   cy    cx   M_lat Nm  s_lat  M_sag Nm  s_sag  s_comb (MPa)")
for r in rows:
    print("{:6.1f} {:8.0f} {:10.0f} {:10.0f} {:5.1f} {:5.1f}  {:6.1f} {:6.2f}  {:6.1f} {:6.2f} {:6.2f}".format(*r))
R = np.array(rows)
for k, nm in ((7, 'lateral'), (9, 'sagittal'), (10, 'combined')):
    i = R[:, k].argmax(); print(f"max {nm}: {R[i, k]:.2f} MPa at z {R[i, 0]:.1f} (A {R[i,1]:.0f}, Ixx {R[i,2]:.0f}, Iyy {R[i,3]:.0f})")

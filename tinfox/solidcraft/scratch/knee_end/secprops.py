"""Section properties of the built thigh (both halves) at given z, from the STL slices: area, centroid, Ixx (about the
x axis through the centroid: bending by side load, y-distance), Iyy (about y: sagittal bending, x-distance), J estimate."""
import sys, numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
ms = [trimesh.load(f'scratch/knee_end/stl/{p}.stl') for p in ('thigh_inner', 'thigh_outer')]
def props(P):
    A = 0; Sx = Sy = Ixx = Iyy = 0
    for g in getattr(P, 'geoms', [P]):
        for ring, sgn in [(g.exterior, 1)] + [(h, -1) for h in g.interiors]:
            c = np.array(ring.coords); x, y = c[:-1, 0], c[:-1, 1]; x1, y1 = c[1:, 0], c[1:, 1]
            cr = x * y1 - x1 * y; a = cr.sum() / 2; s = np.sign(a) * sgn
            A += s * abs(a); Sx += s * np.sign(a) * ((x + x1) * cr).sum() / 6; Sy += s * np.sign(a) * ((y + y1) * cr).sum() / 6
            Iyy += s * np.sign(a) * ((x * x + x * x1 + x1 * x1) * cr).sum() / 12; Ixx += s * np.sign(a) * ((y * y + y * y1 + y1 * y1) * cr).sum() / 12
    xc, yc = Sx / A, Sy / A
    return A, xc, yc, Ixx - A * yc * yc, Iyy - A * xc * xc
def J_est(P):
    J = 0; closed = False
    for g in getattr(P, 'geoms', [P]):
        if len(g.interiors):
            closed = True
            hole = max((Polygon(h) for h in g.interiors), key=lambda h: h.area)
            Am = 0.5 * (Polygon(g.exterior).area + hole.area); pm = 0.5 * (g.exterior.length + hole.exterior.length)
            t = g.area / pm; J += 4 * Am * Am * t / pm
        else:
            A, xc, yc, Ixx, Iyy = props(g); J += A ** 4 / (40 * (Ixx + Iyy))
    return J, closed
for z in [float(v) for v in sys.argv[1:]]:
    polys = []
    for m in ms:
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None: continue
        pl, _ = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -z], [0, 0, 0, 1]]))
        polys += list(pl.polygons_full)
    P = unary_union(polys) if False else MultiPolygon([p for p in polys])   # halves stay separate (seam)
    Pm = unary_union([p.buffer(0.45) for p in polys]).buffer(-0.45)          # halves joined across the 0.8 reveal (tied)
    A, xc, yc, Ixx, Iyy = props(P); Jt, cl = J_est(Pm); Jo = sum(J_est(p)[0] for p in polys)
    b = P.bounds
    tmin = min(p.area / (0.5 * p.exterior.length + 0.5 * sum(h.length for h in p.interiors) + 1e-9) for p in polys)
    print(f"z {z:7.1f}: A {A:7.0f} mm2  centroid x {xc:6.1f} y {yc:5.1f}  Ixx {Ixx:9.0f}  Iyy {Iyy:9.0f} mm4  "
          f"J tied {Jt:9.0f} ({'closed' if cl else 'open'})  J untied {Jo:8.0f} mm4  x {b[0]:.1f}..{b[2]:.1f} y {b[1]:.1f}..{b[3]:.1f}  pieces {len(polys)}")

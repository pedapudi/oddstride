"""Derive the 6061 fork plate outline (x, z) from the built thigh halves: the plate (4 mm, y 50..54 inner / 88..92 outer)
must sit 2.5 mm inside the printed skin at both levels, from z -56 down round the knee; writes plate_outline.json."""
import json, numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon, Point, box
from shapely.ops import unary_union
def slab(stl, y):
    m = trimesh.load(stl); s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    pl, T = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, -y], [0, 0, 0, 1]]))
    # keep the outer boundaries only (holes in the slab are screw/dowel features the plate bridges)
    return unary_union([Polygon(p.exterior) for p in pl.polygons_full]).buffer(7).buffer(-7)   # close screw-recess notches
lim = None
for stl, ys in (('stl/thigh_inner.stl', (49.2, 53.8)), ('stl/thigh_outer.stl', (88.2, 92.8))):
    for y in ys:
        P = slab(stl, y).buffer(-2.5); lim = P if lim is None else lim.intersection(P)
lim = lim.intersection(box(-100, -200, 100, -56))
if isinstance(lim, MultiPolygon): lim = max(lim.geoms, key=lambda g: g.area)
knee = Point(0, -170).buffer(18.0)
P = unary_union([lim, knee.intersection(lim.buffer(6.4))])  # keep a ring of 18 round the knee bolt if the skin allows
P = P.buffer(-3).buffer(3).simplify(0.3)                     # R3 corners min, smooth
if isinstance(P, MultiPolygon):
    print('pieces', [(round(g.area), [round(v, 1) for v in g.bounds]) for g in P.geoms]); P = max(P.geoms, key=lambda g: g.area)
c = np.array(P.exterior.coords)[:-1]
print('plate bbox', [round(v, 1) for v in P.bounds], 'area', round(P.area), 'mm2  mass 4 mm 6061', round(P.area * 4 * 2.7e-3, 1), 'g',
      ' points', len(c))
for z in (-60, -68, -80, -100, -110, -125, -140, -155, -170):
    ln = P.intersection(box(-100, z - .05, 100, z + .05)); print(z, [round(v, 1) for v in (ln.bounds[0], ln.bounds[2])] if not ln.is_empty else None)
Q = P.buffer(0.15, join_style=1).simplify(0.2); q = np.array(Q.exterior.coords)[:-1]
json.dump({'outline_xz': [[round(x, 2), round(z, 2)] for x, z in c], 'pocket_xz': [[round(x, 2), round(z, 2)] for x, z in q]},
          open('plate_outline.json', 'w'))

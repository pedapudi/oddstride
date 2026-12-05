"""Minimum shell wall of the closed thigh (both halves, 0.8 reveal closed) at z sections: distance from each cavity
ring to the exterior, and the y-faces' wall. usage: walls.py z..."""
import sys, numpy as np, trimesh
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
ms = [trimesh.load(f'scratch/knee_end/stl/{p}.stl') for p in ('thigh_inner', 'thigh_outer')]
for z in [float(a) for a in sys.argv[1:]]:
    polys = []
    for m in ms:
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None: continue
        pl, _ = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -z], [0, 0, 0, 1]]))
        polys += list(pl.polygons_full)
    U = unary_union([p.buffer(0.45) for p in polys]).buffer(-0.45)
    res = []
    for g in getattr(U, 'geoms', [U]):
        if g.area < 30: continue
        for h in g.interiors:
            hp = Polygon(h)
            if hp.area < 60: continue                      # screw bores etc.
            # sample the hole ring, distance to the exterior
            ring = LineString(h.coords); d = [g.exterior.distance(ring.interpolate(t, normalized=True)) for t in np.linspace(0, 1, 400)]
            i = int(np.argmin(d)); p = ring.interpolate(i / 399, normalized=True)
            res.append(f"cavity {hp.area:.0f} mm2: min wall {min(d):.2f} at x {p.x:.1f} y {p.y:.1f}")
        if not g.interiors: res.append(f"solid piece {g.area:.0f} mm2 x {g.bounds[0]:.1f}..{g.bounds[2]:.1f} y {g.bounds[1]:.1f}..{g.bounds[3]:.1f}")
    print(f"z {z:.0f}: " + " | ".join(res))

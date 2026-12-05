"""Shared section measurement for the leg form law: width, thickness, crown, edge radius at a z plane."""
import numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
def section_poly(m, z):
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None: return None
    pl, _ = s.to_2D(to_2D=np.array([[1,0,0,0],[0,1,0,0],[0,0,1,-z],[0,0,0,1]]))
    P = unary_union([Polygon(p.exterior) for p in pl.polygons_full])
    if P.is_empty: return None
    if P.geom_type == 'MultiPolygon': P = max(P.geoms, key=lambda g: g.area)
    return P
def fit_circle(p):
    A = np.c_[2*p[:,0], 2*p[:,1], np.ones(len(p))]; b = (p**2).sum(1)
    c = np.linalg.lstsq(A, b, rcond=None)[0]; return c[:2], np.sqrt(max(c[2] + c[0]**2 + c[1]**2, 0))
def outer_corner_r(P, side):
    """radius of the outer-face (+y) corner on the front (+x) or rear (-x) side: iterative circle fit to the
    boundary stretch lying >0.3 mm from both bounding edges and within 1.1 r of both (r from the previous fit)."""
    ring = P.exterior; n = max(int(ring.length / 0.25), 200)
    pts = np.array([ring.interpolate(ring.length * i / n).coords[0] for i in range(n)])
    x0, y0, x1, y1 = P.bounds; xe = x1 if side > 0 else x0
    # outer-face edge height: y of the boundary at 0.5 of the half-width on the outer side, whichever larger of the flat
    ye = y1
    dx = np.abs(xe - pts[:, 0]); dy = ye - pts[:, 1]
    r = 20.0
    for _ in range(4):
        k = (dx > 0.3) & (dy > 0.3) & (dx < 1.1*r) & (dy < 1.1*r)
        if k.sum() < 6: return None
        _, r2 = fit_circle(pts[k]); 
        if not np.isfinite(r2) or r2 < 0.2: return None
        r = min(r2, 60.0)
    return float(r)
def section_union(ms, z):
    ps = [p for p in (section_poly(m, z) for m in ms) if p is not None]
    if not ps: return None
    P = unary_union([p.buffer(0.02) for p in ps]).buffer(-0.02)
    full = P.bounds
    if P.geom_type == 'MultiPolygon': P = max(P.geoms, key=lambda g: g.area)
    return Polygon(P.exterior), full
def measure(m, z):
    r = section_union(m if isinstance(m, list) else [m], z)
    if r is None: return None
    P, fb = r
    x0, y0, x1, y1 = P.bounds
    # crown: top-face height at the centre minus at 80 percent of the way to the front/rear edge
    def ytop(x):
        ln = P.intersection(Polygon([(x-0.2,-500),(x+0.2,-500),(x+0.2,500),(x-0.2,500)]))
        return None if ln.is_empty else ln.bounds[3]
    xc = 0.5*(x0+x1); hw = 0.5*(x1-x0)
    yc = ytop(xc); ye = [ytop(xc+f*0.8*hw) for f in (-1, 1)]
    crown = None if yc is None or None in ye else float(yc - min(ye))
    return dict(z=z, x_front=float(x1), x_rear=float(x0), y_in=float(fb[1]), y_out=float(fb[3]), area=float(P.area),
                crown=crown, r_front=outer_corner_r(P, 1), r_rear=outer_corner_r(P, -1))

"""Numeric helpers: shin interface numbers at the nominal parameters, the rod-fan and horn-gap keep-outs, and the x extent of
the printed shin inside a y band (from STL sections)."""
import math, numpy as np
KZ = -170.0; PX = 28 * math.cos(math.radians(78)); PZ = KZ + 28 * math.sin(math.radians(78)); FOOTZ = -318.0
def u(d): return math.cos(math.radians(d)), math.sin(math.radians(d))
def fan_poly(w_rod=5.75, L=60.0, A1=-68.0, A2=44.0, steps=8):
    rel = [(0.0, 0.0)]; n1 = u(A1 - 90); rel.append((w_rod * n1[0], w_rod * n1[1]))
    for k in range(steps + 1):
        a = A1 + (A2 - A1) * k / steps; d = u(a)
        if k == 0: rel.append((w_rod * n1[0] + L * d[0], w_rod * n1[1] + L * d[1]))
        elif k == steps:
            n2 = u(A2 + 90); rel.append((w_rod * n2[0] + L * d[0], w_rod * n2[1] + L * d[1]))
        else:
            r = math.hypot(L, w_rod) / math.cos(math.radians((A2 - A1) / steps / 2)); rel.append((r * d[0], r * d[1]))
    n2 = u(A2 + 90); rel.append((w_rod * n2[0], w_rod * n2[1]))
    return [(PX + a, PZ + b) for a, b in rel]
def horn_gap_poly(a0=-9.5):
    c, s = math.cos(math.radians(78)), math.sin(math.radians(78)); pts = []
    for a, b in [(a0, -25), (a0, 25), (25, 25), (25, -25)]:
        pts.append((PX + a * c + b * s, PZ + a * s - b * c))
    return pts
def band_extent(meshes, z, y0, y1):
    """x range of the union of the meshes' sections at z, restricted to y0..y1 (min over the band)."""
    from shapely.geometry import box
    from shapely.ops import unary_union
    polys = []
    for m in meshes:
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None: continue
        T = np.eye(4); T[2, 3] = -z; p2, _ = s.to_2D(to_2D=T); polys += [g.buffer(0) for g in p2.polygons_full]
    if not polys: return None
    P = unary_union([g.buffer(0.02) for g in polys]).buffer(-0.02)
    lo, hi = -1e9, 1e9
    for y in np.linspace(y0, y1, 7):
        ln = P.intersection(box(-60, y - 0.01, 60, y + 0.01))
        if ln.is_empty: return None
        lo = max(lo, ln.bounds[0]); hi = min(hi, ln.bounds[2])
    return lo, hi

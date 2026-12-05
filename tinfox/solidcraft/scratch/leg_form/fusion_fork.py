"""Same open-fork check on the Fusion Leg v46 thigh mesh (cheek sections = convex hull of each cheek's section points)."""
import sys, math, numpy as np, trimesh
from shapely.geometry import MultiPoint
sys.path.insert(0, 'scratch/leg_form'); from fusion_scene import fl
m = trimesh.util.concatenate([trimesh.Trimesh(v, f, process=False) for k in ('motor cradle and thigh', 'secondary structural') for n, v, f, T in fl(k)])
FOOT = np.array([128.2, 71.0, -244.0])
for z in (-125.0, -140.0):
    v = np.asarray(m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1]).vertices)[:, :2] + [0, 3.0]
    cs = [MultiPoint([tuple(p) for p in v[v[:, 1] < 71]]).convex_hull, MultiPoint([tuple(p) for p in v[v[:, 1] > 71]]).convex_hull]
    d = cs[1].centroid.y - cs[0].centroid.y; xc = np.mean([c.centroid.x for c in cs])
    def I_y(c):
        x0, y0, x1, y1 = c.bounds; X, Y = np.meshgrid(np.arange(x0, x1, .25), np.arange(y0, y1, .25)); from shapely import contains_xy
        k = contains_xy(c, X, Y); return (((X[k] - c.centroid.x) ** 2).sum() * .0625), k.sum() * .0625
    (I1, a1) = I_y(cs[0]); c1 = max(abs(cs[0].bounds[0] - cs[0].centroid.x), abs(cs[0].bounds[2] - cs[0].centroid.x))
    for name, fn, fs, prod in (('2xOP', 500, 300, 2060), ('abuse', 500, 600, 2060)):
        F = np.array([-0.5 * fn, fs, 0.866 * fn]); M = np.cross(FOOT - [xc, 71, z], F) / 1000
        Fch = abs(M[2]) * 1e3 / d; s_lat = Fch * 30 * c1 / I1
        A = sum(c.area for c in cs); Iyy = sum(I_y(c)[0] + c.area * (c.centroid.x - xc) ** 2 for c in cs)
        cx = max(max(abs(c.bounds[0] - xc), abs(c.bounds[2] - xc)) for c in cs)
        s_ax = (abs(F[2]) + prod) / A; s_mx = abs(M[0]) * 1e3 / d / (A / 2); s_sag = (abs(M[1]) + abs(prod * (-25 - xc) / 1000)) * 1e3 * cx / Iyy
        tau = 1.5 * Fch / a1; vm = math.sqrt((s_ax + s_mx + s_sag + s_lat) ** 2 + 3 * tau ** 2)
        print(f"Fusion fork z {z:.0f} {name}: cheeks {[round(c.area) for c in cs]} mm2 hull, spacing {d:.1f}, cheek I {I1:.0f} mm4; "
              f"lateral {s_lat:.1f} + ax {s_ax:.1f} + side {s_mx:.1f} + sag {s_sag:.1f}, tau {tau:.1f} -> VM {vm:.0f} MPa (x{vm / 15:.1f} on 15; 6061 x{276 / vm:.2f})")

"""Hand section check of the thigh at 2x loads (stand pose hip 30 / knee -60, thigh frame).
Loads at the foot (128.2, 71, -244): 2 x body share (17 kg, trot diagonal, 3 g: 250 N -> 500 N vertical) and
2 x 300 N side load (600 N along y); plus the knee-motor reaction 17 N m -> pushrod 1.03 kN along the thigh at x -22..-28."""
import sys, math, numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
sys.path.insert(0, 'scratch/leg_form'); import importlib.util
spec = importlib.util.spec_from_file_location('sp', 'scratch/leg_form/secprops.py')
ms = [trimesh.load(f'scratch/leg_form/stl/{p}.stl') for p in ('thigh_inner', 'thigh_outer')]
def sect(z):
    polys = []
    for m in ms:
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1]); pl, _ = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -z], [0, 0, 0, 1]]))
        polys += list(pl.polygons_full)
    return polys
def pprops(polys):
    A = sum(p.area for p in polys); xc = sum(p.centroid.x * p.area for p in polys) / A; yc = sum(p.centroid.y * p.area for p in polys) / A
    Ixx = Iyy = 0.0
    for p in polys:   # triangulate-free: fine grid integration (0.25 mm)
        x0, y0, x1, y1 = p.bounds; xs = np.arange(x0, x1, .25) + .125; ys = np.arange(y0, y1, .25) + .125
        X, Y = np.meshgrid(xs, ys); from shapely import contains_xy
        msk = contains_xy(p, X, Y); Ixx += ((Y[msk] - yc) ** 2).sum() * .0625; Iyy += ((X[msk] - xc) ** 2).sum() * .0625
    return A, xc, yc, Ixx, Iyy
MU = 0.6
LCS = {  # name: (normal N, side N, pushrod N, allowable printed in the layer plane, across layers)
    'S  sustained stand 1g on 4 feet': (42.0, 0.0, 1030.0 * (74.0 * 42.0 / 1000) / 17.0, 15.0, 15.0),
    '2xOP 2 x (3g trot 250 N, mu 0.6 side 150 N)': (500.0, 2 * MU * 250.0, 2060.0, 15.0, 15.0),
    'A  abuse 2 x (250 N + 300 N side) (info)': (500.0, 600.0, 2060.0, 15.0, 15.0)}
FOOT = np.array([128.2, 71.0, -244.0])
for z in [float(a) for a in sys.argv[1:] if not a.startswith("--")]:
    polys = sect(z); A, xc, yc, Ixx, Iyy = pprops(polys)
    if '--composite' in sys.argv and -185 < z < -56:   # add the two 6061 plates as printed-equivalent area (n = E_6061 / E_print)
        import json as _jj
        from shapely.geometry import box as _bx
        _PL = Polygon(_jj.load(open('scratch/leg_form/plate_outline.json'))['outline_xz']); n = 69 / 4.5
        ln = _PL.intersection(_bx(-100, z - .05, 100, z + .05))
        if not ln.is_empty:
            x0, x1 = ln.bounds[0], ln.bounds[2]; w = x1 - x0; t = 5.0; Ap = n * w * t
            parts = [(A, xc, yc, Ixx, Iyy)] + [(Ap, 0.5 * (x0 + x1), yp, n * w * t ** 3 / 12, n * t * w ** 3 / 12) for yp in (51.5, 90.5)]
            At = sum(p[0] for p in parts); xt = sum(p[0] * p[1] for p in parts) / At; yt = sum(p[0] * p[2] for p in parts) / At
            Ixx = sum(p[3] + p[0] * (p[2] - yt) ** 2 for p in parts); Iyy = sum(p[4] + p[0] * (p[1] - xt) ** 2 for p in parts)
            A, xc, yc = At, xt, yt; print(f"   (composite with 6061 plates, n {n:.1f}: printed stresses below)")
    cy = max(max(abs(p.bounds[1] - yc), abs(p.bounds[3] - yc)) for p in polys)
    cx = max(max(abs(p.bounds[0] - xc), abs(p.bounds[2] - xc)) for p in polys)
    joined = unary_union([p.buffer(0.45) for p in polys]).buffer(-0.45)
    closed = joined.geom_type == 'Polygon' and len(joined.interiors) > 0
    if closed:
        hole = max((Polygon(h) for h in joined.interiors), key=lambda h: h.area)
        Am = 0.5 * (Polygon(joined.exterior).area + hole.area); pm = 0.5 * (joined.exterior.length + hole.exterior.length)
        t = joined.area / pm; J = 4 * Am * Am * t / pm; geo = f"closed cell A_m {Am:.0f} mm2, mean wall {t:.2f} mm, J {J:.0f} mm4"
    else:
        cs = sorted(polys, key=lambda p: p.centroid.y); d = cs[-1].centroid.y - cs[0].centroid.y
        a1, xc1, yc1, Ixx1, Iyy1 = pprops([cs[0]]); a2, _, _, _, Iyy2 = pprops([cs[-1]]); Ich = min(Iyy1, Iyy2); ach = min(a1, a2)
        c1 = max(abs(cs[0].bounds[0] - xc1), abs(cs[0].bounds[2] - xc1))
        J = sum(pprops([p])[0] ** 4 / (40 * (pprops([p])[3] + pprops([p])[4])) for p in cs)
        Lopen = 60.0; arm = Lopen / 2       # cheeks guided at the box end and at the knee bolt: max lateral moment F L / 2
        geo = f"open fork, cheek spacing {d:.1f} mm, cheek in-plane I {Ich:.0f} mm4, J (open) {J:.0f} mm4"
    print(f"\nz {z:.0f}: A {A:.0f} mm2, centroid ({xc:.1f}, {yc:.1f}), Ixx {Ixx:.0f} mm4 (side bending), Iyy {Iyy:.0f} mm4 (sagittal); {geo}")
    for name, (fn, fs, prod, al_in, al_x) in LCS.items():
        F = np.array([-0.5 * fn, fs, 0.866 * fn]); M = np.cross(FOOT - np.array([xc, yc, z]), F) / 1000.0
        Mrod = prod * (-25.0 - xc) / 1000.0; T = abs(M[2]) * 1e3
        s_ax = (abs(F[2]) + prod) / A; s_mx = abs(M[0]) * 1e3 * cy / Ixx; s_my = (abs(M[1]) + abs(Mrod)) * 1e3 * cx / Iyy
        if closed:
            tau = T / (2 * Am * t); s_lat = 0.0; extra = f"q {T / (2 * Am):.1f} N/mm"
        else:
            Fch = T / d; s_lat = Fch * arm * c1 / Ich; tau = 1.5 * Fch / ach; extra = f"cheek lateral {Fch:.0f} N, {s_lat:.1f} MPa"
        sig = s_ax + s_mx + s_my + s_lat; vm = math.sqrt(sig ** 2 + 3 * tau ** 2); tx = math.sqrt(3) * tau
        ok = vm <= al_in and tx <= al_x
        print(f"   {name:36s} Mx {M[0]:6.1f} My {M[1] - Mrod:6.1f} T {M[2]:6.1f} N m | sigma {sig:5.1f} (ax {s_ax:.1f}, side {s_mx:.1f}, sag {s_my:.1f}"
              + (f", lat {s_lat:.1f}" if not closed else "") + f") tau {tau:4.1f} | VM {vm:5.1f}/{al_in:.0f}, sqrt3 tau {tx:4.1f}/{al_x:.0f} "
              f"-> {'PASS' if ok else 'FAIL'} ({max(vm / al_in, tx / al_x):.2f}); 6061-T6 margin {276 / vm:.1f}; {extra}")

# ---- fork with the two 6061 plates (4 mm, y 50..54 and 88..92), tied plate-tube-plate at the clamp (z -68) and
# plate-sleeve-plate at the knee bolt (z -170): the plates are taken to carry all fork loads (conservative for them);
# the printed cheeks follow at the plates' strain: sigma_print = sigma_6061 x E_print / E_6061 (4.5 / 69 GPa)
import json as _j
from shapely.geometry import box as _box
PL = Polygon(_j.load(open('scratch/leg_form/plate_outline.json'))['outline_xz']); T_PL, D_PL, Z_T, Z_B = 5.0, 39.0, -68.0, -170.0
def plate_w(z):
    ln = PL.intersection(_box(-100, z - .05, 100, z + .05)); x0, x1 = ln.bounds[0], ln.bounds[2]
    hole = 8.4 if abs(z - Z_B) < 4.3 else (4.5 if abs(z - Z_T) < 2.3 else 0.0)
    return x0, x1, hole
if '--plates' in sys.argv or True:
    print("\nFORK WITH 6061 PLATES (2 x 5 mm, spacing 39 mm, ties at z -68 and -170):")
    for z in (-68.0, -90.0, -110.0, -125.0, -140.0, -155.0, -170.0):
        x0, x1, hole = plate_w(z); w = x1 - x0; xc = 0.5 * (x0 + x1); A = T_PL * (w - hole); I = T_PL * (w ** 3 - hole ** 3) / 12
        line = f"z {z:6.0f}: plate x {x0:.1f}..{x1:.1f} (w {w:.1f}{', hole ' + str(hole) if hole else ''}) A {A:.0f} mm2 I {I:.0f} mm4 |"
        for name, (fn, fs, prod, al_in, al_x) in LCS.items():
            F = np.array([-0.5 * fn, fs, 0.866 * fn]); M = np.cross(FOOT - np.array([xc, 71.0, z]), F) / 1000.0
            T = abs(M[2]) * 1e3; Flat = T / D_PL; Mlat = Flat * abs((Z_T - Z_B) / 2 - (Z_T - z))
            Msag = (abs(M[1]) + abs(prod * (-25.0 - xc) / 1000.0)) * 1e3
            s_ax = (abs(F[2]) + prod) / (2 * A) + abs(M[0]) * 1e3 / D_PL / A
            s_b = (Mlat + Msag / 2) * (w / 2) / I; tau = 1.5 * Flat / A; vm = math.sqrt((s_ax + s_b) ** 2 + 3 * tau ** 2)
            line += f" {name.split()[0]} {vm:5.1f} MPa (6061 x{276 / vm:4.1f}, print {vm * 4.5 / 69:4.1f})"
        print(line)

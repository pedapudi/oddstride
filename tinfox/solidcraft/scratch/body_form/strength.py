"""Printed-part strength at the published load cases (scratch/topD/mechanical_strength.py skin_strips):
pan 80 N handling = 1200 N.mm on a 60 mm floor strip; crown 40 N = 600 N.mm on a 60 mm roof strip; and 3 g on the
nose cantilever (lidar 0.17 kg at X 160, camera 0.15 kg at X 243, nose self weight). Sections are rasterised with
point-in-solid tests (0.4 x 0.1 mm). ASA Z screen 27 MPa."""
import numpy as np, trimesh, json
def section(m, x, y0, y1, z0, z1, dy=.4, dz=.1):
    """Rasterised cut of mesh m at X = x inside the window: even-odd test against the plane-cut segments."""
    seg = trimesh.intersections.mesh_plane(m, [1, 0, 0], [x, 0, 0])[:, :, 1:]      # (n, 2, [y, z])
    k = (np.maximum(seg[:, 0, 1], seg[:, 1, 1]) >= z0) & (np.minimum(seg[:, 0, 1], seg[:, 1, 1]) <= z1) & \
        (np.maximum(seg[:, 0, 0], seg[:, 1, 0]) >= y0 - 1e3)
    seg = seg[k]; ya, za, yb, zb = seg[:, 0, 0], seg[:, 0, 1], seg[:, 1, 0], seg[:, 1, 1]
    Y, Z = np.meshgrid(np.arange(y0, y1, dy) + dy / 2, np.arange(z0, z1, dz) + dz / 2)
    Yp, Zp = Y.ravel(), Z.ravel(); ins = np.zeros(len(Yp), bool)
    for i in range(0, len(Yp), 2000):
        y, z = Yp[i:i + 2000, None], Zp[i:i + 2000, None]
        c = ((za > z) != (zb > z)) & (y < ya + (z - za) * (yb - ya) / np.where(zb == za, 1e-12, zb - za))
        ins[i:i + 2000] = c.sum(1) % 2 == 1
    z = Zp[ins]; dA = dy * dz
    if len(z) < 10: return None
    zc = z.mean(); I = ((z - zc) ** 2).sum() * dA; c = max(z.max() - zc, zc - z.min())
    return len(z) * dA, I, c
def strips(stl, xs, ywins, zwin, M):
    m = trimesh.load(stl); worst = (0, None)
    for x in xs:
        for y0, y1 in ywins:
            r = section(m, x, y0, y1, *zwin)
            if r is None: continue
            A, I, c = r; s = M * c / I
            if s > worst[0]: worst = (round(s, 2), dict(x=x, y=[y0, y1], area_mm2=round(A, 1), I_mm4=round(I, 1)))
    return worst
W = [(-90, -30), (-30, 30), (30, 90)]
out = dict(pan_80N=strips('out_A_Pan.stl', np.arange(-90, 91, 15.), W, (-62.4, -45), 1200.),
           crown_40N=strips('out_A_Hood.stl', np.arange(-15, 100, 15.), W, (100, 112.2), 600.),
           nose_roof_40N=strips('out_A_Nose.stl', np.arange(110, 231, 15.), [(-85, -55), (55, 85)], (100, 121.5), 600.))   # beside the lidar bore (the puck covers the centre)
nose = trimesh.load('out_A_Nose.stl'); g = 3 * 9.81; mn = nose.volume * 1.07e-6   # ASA 1.07 g/cm3
xn = nose.center_mass[0]
M = lambda x: g * (0.17 * max(166 - x, 0) + 0.15 * max(219 - x, 0) + mn * max(xn - x, 0))   # N.mm
for x in (139., 166., 200.):
    A, I, c = section(nose, x, -110, 110, 50, 130., .5, .2)
    out[f'nose_3g_X{int(x)}'] = dict(moment_Nmm=round(M(x), 1), stress_mpa=round(M(x) * c / I, 3), area_mm2=round(A))
# moments above are in N*mm since lengths are mm and forces N
Fz = g * (0.17 + 0.15 + mn); Mp = M(138.7)
out['nose_mass_kg'] = round(mn, 3)
out['nose_posts'] = dict(total_vertical_N=round(Fz, 1), moment_about_posts_Nmm=round(Mp, 1),
                         note='two M4 posts 100 mm apart in Y on one X line; the overturning moment is reacted by the post lands '
                              'and the nose floor bearing on the hood tabs (lever ~37 mm to the split) -> %.1f N' % (Mp / 37.))
print(json.dumps(out, indent=1)); json.dump(out, open('strength.json', 'w'), indent=1)

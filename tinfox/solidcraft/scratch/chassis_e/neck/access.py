#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Straight-tool access to the brow root bolt heads through the L2 bore (L2 off).

For each root bolt head (x = the bolt land's front face, y, z 57) it casts straight lines to points spread over the
collar's open lip disc (centre M.L2['lip'], normal along the L2 axis, radius e_col_ri 40.5 less 3 mm for the key's
shank) and reports the share that leave the brow without touching it, and the longest free line (the key length
needed). A hex key enters the head along the bolt axis (x); a ball-end key turns up to about 25 deg off axis, so
lines more than 25 deg from x are reported separately. Usage: access.py BROW_STL X_LAND
"""
import sys, pathlib, numpy as np, trimesh
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'forms'))
import os; os.environ.setdefault('CHASSIS_E_FORM', 'exposed')
import masters as M
m = trimesh.load(sys.argv[1]); xl = float(sys.argv[2])
a = np.array(M.L2['a']); lip = np.array(M.L2['lip'])
u = np.array([0, 1.0, 0]); v = np.cross(a, u)
pts = [lip + r * (np.cos(t) * u + np.sin(t) * v) for r in (0, 12, 24, 37.5) for t in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
for y in (-16, -4, 4, 16):
    h = np.array([xl + 0.3, y, 57.0]); free = []; 
    for p in pts:
        d = p - h; L = np.linalg.norm(d); d = d / L
        locs, _, _ = m.ray.intersects_location([h], [d])
        hit = [np.linalg.norm(q - h) for q in locs if np.linalg.norm(q - h) < L - 0.5]
        if not hit:
            free.append((np.degrees(np.arccos(d[0])), L))
    ok25 = [f for f in free if f[0] <= 25]
    print(f'bolt y {y:+3d}: free lines {len(free)}/{len(pts)}, within 25 deg of the axis {len(ok25)}'
          + (f', smallest angle {min(f[0] for f in free):.1f} deg, length {min(free)[1]:.0f} mm' if free else ''))

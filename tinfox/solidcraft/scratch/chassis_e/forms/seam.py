#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Crease across the neck/body and tail/body seams: angle between the skin normals 1.5 mm either side of the end-frame
face, on the roof and the upper shoulder (rays down, then rays inward at the shoulder)."""
import numpy as np, trimesh, masters as M
m = trimesh.load('skin.stl')
def hit(o, d):
    loc, ri, ti = m.ray.intersects_location([o], [d])
    if not len(loc): return None
    k = np.argmin(np.linalg.norm(loc - o, axis=1)); return loc[k], m.face_normals[ti[k]]
for X in (M.FO, -M.FO):
    out = []
    for y in (10, 30, 46, 55, 62, 66, 69):
        a = hit([X - 1.5, y, 200], [0, 0, -1]); b = hit([X + 1.5, y, 200], [0, 0, -1])
        if a and b:
            out.append((y, round(float(np.degrees(np.arccos(np.clip(a[1] @ b[1], -1, 1)))), 1), round(a[0][2], 1), round(b[0][2], 1)))
    print('seam x', X, out)

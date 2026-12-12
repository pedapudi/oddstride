import json, numpy as np, trimesh
idx = json.load(open('fixed/index.json'))
m = trimesh.load(f"fixed/{idx['EndFrame']}.stl")
V = m.vertices
for x0, x1 in ((112, 125), (125, 132), (132, 146), (146, 160), (160, 170), (170, 177)):
    s = V[(V[:, 0] >= x0) & (V[:, 0] <= x1)]
    top = s[s[:, 2] > 40]
    print(x0, x1, 'zmax', s[:, 2].max().round(1), 'top>40 |Y| range', np.round([np.abs(top[:, 1]).min(), np.abs(top[:, 1]).max()], 1) if len(top) else None)
# plane section at Z 48.5
sec = m.section(plane_origin=[0, 0, 48.5], plane_normal=[0, 0, 1])
if sec is not None:
    P = sec.vertices; print('Z48.5 section X', P[:, 0].min().round(1), P[:, 0].max().round(1), 'Y', P[:, 1].min().round(1), P[:, 1].max().round(1))
    for x in (115, 135, 150, 165, 175):
        s = P[np.abs(P[:, 0] - x) < 2]; print(' X', x, np.unique(np.round(s[:, 1])).tolist()[:20])

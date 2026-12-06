import json, math, numpy as np, trimesh
P = json.load(open('body_v8_params.json')); WC = np.array(P['WC'])
pane = trimesh.load('out/VisorPane.stl'); c = pane.center_mass
L = np.array(P['LENS']); fnw = (WC - L) / np.linalg.norm(WC - L)
print('WC', WC, 'pane c', c, 'pane offset along outward normal', (np.array([c[0], c[2]]) - WC) @ fnw)
hs = trimesh.load('out/HeadShell.stl')
o = np.array([WC[0], 0, WC[1]]) - 6 * np.array([fnw[0], 0, fnw[1]]); d = np.array([fnw[0], 0, fnw[1]])
loc, ri, _ = hs.ray.intersects_location([o], [d], multiple_hits=True); print('shell hits along normal from WC-6:', sorted(round(float((l - o) @ d) - 6, 2) for l in loc))

"""Where the sphinx front leg (roll 40, hip -90, knee -154) meets the v4 nose: contact points, nose sampled vs leg."""
import numpy as np, trimesh
from scipy.spatial import cKDTree
from common import *
kin, meshes = kinematics()
l, q = 'FL', (40, -90, -154)
D = kin.deltas({l: kin.sc_values(l, q)}); L = []
for nm, (o, V, F) in meshes.items():
    if not kin.occ[o].startswith(l + '_'): continue
    M = D[o].copy(); M[1, 3] += 10
    m = trimesh.Trimesh(V @ M[:3, :3].T + M[:3, 3], F, process=False); P, _ = trimesh.sample.sample_surface_even(m, 20000)
    L.append((nm, cKDTree(np.vstack([P, m.vertices]))))
for b in ('Nose', 'NoseKeel'):
    m = trimesh.load(f'out_C_{b}.stl'); P, _ = trimesh.sample.sample_surface_even(m, 80000)
    for nm, t in L:
        d, _ = t.query(P); i = np.argsort(d)[:3]
        if d[i[0]] < 8: print(b, nm, [(np.round(P[k], 1).tolist(), round(float(d[k]), 2)) for k in i])

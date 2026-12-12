import numpy as np, trimesh
from scipy.spatial import cKDTree
from common import *
kin, meshes = kinematics()
m = trimesh.load('out_B_Nose.stl'); S, _ = trimesh.sample.sample_surface_even(m, 200000); t = cKDTree(S)
inside = None
for l in ('FL',):
    for h in (-90,):
        D = kin.deltas({l: kin.sc_values(l, (40, h, -154))})
        for nm, (o, V, F) in meshes.items():
            if not kin.occ[o].startswith(l + '_'): continue
            M = D[o].copy(); M[1, 3] += 10
            Q = V @ M[:3, :3].T + M[:3, 3]
            d, i = t.query(Q); j = int(np.argmin(d))
            if d[j] < 3: print(kin.occ[o], nm[:40], round(float(d[j]), 2), 'leg pt', Q[j].round(1), 'skin pt', S[i[j]].round(1))

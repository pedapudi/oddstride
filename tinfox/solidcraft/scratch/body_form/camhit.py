import trimesh, numpy as np
from scipy.spatial import cKDTree
a = trimesh.load('out_B_CameraReserve.stl'); b = trimesh.load('out_B_Nose.stl')
P, _ = trimesh.sample.sample_surface_even(b, 400000); t = cKDTree(P)
A, _ = trimesh.sample.sample_surface_even(a, 40000)
d, _ = t.query(A); m = d < 0.6
print('reserve surface points within 0.6 of the skin:', int(m.sum()), 'min', d.min().round(2))
if m.any(): Q = A[m]; print(Q.min(0).round(1), Q.max(0).round(1))
# skin points inside the reserve box (oriented): use reserve convex hull
h = a.convex_hull; ins = h.contains(P[::4]); print('skin points inside reserve:', int(ins.sum()))
if ins.any(): Q = P[::4][ins]; print(Q.min(0).round(1), Q.max(0).round(1))

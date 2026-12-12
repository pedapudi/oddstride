import numpy as np, trimesh
m = trimesh.load('out_C_CameraReserve.stl'); V = m.vertices
print('all', V.min(0).round(1), V.max(0).round(1))
q = V[V[:, 1] < -45.5]; print('plug', q.min(0).round(1), q.max(0).round(1))

import trimesh, numpy as np, math
b = trimesh.load('out_B_Nose.stl'); P, _ = trimesh.sample.sample_surface_even(b, 400000)
T = math.radians(17.9); u = np.array([math.sin(T), math.cos(T)]); n = np.array([math.cos(T), -math.sin(T)])
d = P[:, [0, 2]] - [289.7, 66.]
U = d @ u; N = d @ n
m = (np.abs(P[:, 1]) < 40) & (N > -28) & (N < -2) & (U < -10)
print(np.unique(np.round(U[m], 1), return_counts=True))

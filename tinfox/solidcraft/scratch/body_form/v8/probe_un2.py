import numpy as np, trimesh, json, math, itertools
P = json.load(open('body_v8_params.json')); b = math.radians(P['BETA']); AX = np.array([math.cos(b), 0, -math.sin(b)])
D = [np.array(v, float) / np.linalg.norm(v) for v in itertools.product((-1, 0, 1), repeat=3) if any(v)] + [AX, -AX]
m = trimesh.load('out/HeadShell.stl'); pts, fi = trimesh.sample.sample_surface_even(m, 20000); nr = m.face_normals[fi]; ok = np.zeros(len(pts), bool)
for d in D:
    idx = np.where((nr @ d >= -0.02) & ~ok)[0]; o = pts[idx] + nr[idx] * 0.2 + d * 0.05
    hit = m.ray.intersects_any(o, np.repeat(d[None], len(o), 0)); ok[idx[~hit]] = True
u = pts[~ok]; un = nr[~ok]; print(len(u))
for p_, n_ in zip(u[::max(1, len(u)//40)], un[::max(1, len(u)//40)]): print(p_.round(1), n_.round(2))

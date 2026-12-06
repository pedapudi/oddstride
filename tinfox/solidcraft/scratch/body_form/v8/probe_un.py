import numpy as np, trimesh, json, math
P = json.load(open('body_v8_params.json')); b = math.radians(P['BETA']); AX = np.array([math.cos(b), 0, -math.sin(b)])
m = trimesh.load('out/HeadShell.stl'); pts, fi = trimesh.sample.sample_surface_even(m, 12000); nr = m.face_normals[fi]; ok = np.zeros(len(pts), bool)
for d in [np.array(v, float) for v in ([1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1])] + [AX, -AX]:
    idx = np.where((nr @ d >= -0.02) & ~ok)[0]; o = pts[idx] + nr[idx] * 0.2 + d * 0.05
    hit = m.ray.intersects_any(o, np.repeat(d[None], len(o), 0)); ok[idx[~hit]] = True
u = pts[~ok]; un = nr[~ok]
H, e = np.histogramdd(u, bins=[np.arange(275, 380, 15), [-60, -30, 0, 30, 60], np.arange(-25, 110, 15)])
for i, j, k in zip(*np.nonzero(H > 15)): print(e[0][i], e[1][j], e[2][k], int(H[i, j, k]), np.round(un[(u[:,0]>=e[0][i])&(u[:,0]<e[0][i+1])&(u[:,1]>=e[1][j])&(u[:,1]<e[1][j+1])&(u[:,2]>=e[2][k])&(u[:,2]<e[2][k+1])].mean(0),2))

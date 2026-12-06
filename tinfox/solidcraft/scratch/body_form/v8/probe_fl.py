import sys, os, numpy as np, trimesh
os.chdir('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form'); sys.path.insert(0, 'v7')
import uswept
m = trimesh.load('v8/out/BandL.stl'); P, _ = trimesh.sample.sample_surface_even(m, 30000); P = np.vstack([P, m.vertices])
d = uswept.swept(P)
bad = P[d < 5.25]
print('bad n', len(bad))
if len(bad):
    print('X', bad[:, 0].min().round(1), bad[:, 0].max().round(1), 'Y', bad[:, 1].min().round(1), bad[:, 1].max().round(1), 'Z', bad[:, 2].min().round(1), bad[:, 2].max().round(1))
    for x0 in range(-100, 101, 10):
        s = (P[:, 0] >= x0) & (P[:, 0] < x0 + 10)
        if s.any(): print(x0, round(float(d[s].min()), 2), P[s][np.argmin(d[s])].round(1))
m = trimesh.load('v8/out/Neck.stl'); P, _ = trimesh.sample.sample_surface_even(m, 30000); P = np.vstack([P, m.vertices]); d = uswept.swept(P)
bad = P[d < 5.25]; print('neck bad', len(bad))
if len(bad): print('X', bad[:, 0].min().round(1), bad[:, 0].max().round(1), 'Y', np.abs(bad[:, 1]).min().round(1), np.abs(bad[:, 1]).max().round(1), 'Z', bad[:, 2].min().round(1), bad[:, 2].max().round(1))
# test points: the corner (165, 55, 46.5) moved up / in
for dz in (0, 1, 2, 3, 4):
    for dy in (0, 1, 2, 3):
        print('dz', dz, 'dy', dy, round(float(uswept.swept(np.array([[165.0, 55.0 - dy, 46.5 + dz], [175.0, 55.0 - dy, 46.5 + dz], [155.0, 55.0 - dy, 46.5 + dz]])).min()), 2))

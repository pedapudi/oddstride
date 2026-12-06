import numpy as np, trimesh
B = trimesh.load('out/BandL.stl')
for x in (22.9, 67.9):
    for y in (57.5, 60, 62, 62.5):
        loc, _, _ = B.ray.intersects_location([[x, y, 0.0]], [[0, 0, -1.0]], multiple_hits=True)
        z = sorted(loc[:, 2].round(2).tolist(), reverse=True); print('post', x, y, z, 'clear to post bottom -55.95:', round(-55.95 - z[0], 2) if z else None, 'wall', round(z[0] - z[1], 2) if len(z) > 1 else None)
for n in ('InletMesh', 'ExhMesh', 'HeadShell', 'SensorPlate', 'RootBlock', 'Fence', 'BellyPan'):
    m = trimesh.load(f'out/{n}.stl'); print(n, m.bounds.round(2).tolist(), 'wt', m.is_watertight, 'vol', round(float(m.volume)))

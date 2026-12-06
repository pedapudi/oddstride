import numpy as np, trimesh
for n in ('BandL', 'BandR', 'BellyPan'):
    m = trimesh.load(f'out/{n}.stl')
    for y in (48, 50, 54, 58, 62, 64, -48, -50, -54, -58, -62, -64):
        o = np.array([[68.0, y, 0.0]]); loc, ri, _ = m.ray.intersects_location(o, [[0, 0, -1.0]], multiple_hits=True)
        if len(loc): print(n, y, sorted(np.round(loc[:, 2], 2).tolist(), reverse=True))

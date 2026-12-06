import sys, numpy as np, trimesh
O = sys.argv[1]
def holes(m, pts):
    r = {}
    for x, y in pts:
        loc, _, _ = m.ray.intersects_location([[x, y, -60.0]], [[0, 0, 1.0]], multiple_hits=True)
        z = sorted(np.asarray(loc).reshape(-1, 3)[:, 2].round(2).tolist()); r[(x, y)] = z[:4]
    return r
P = [(118.0, 14.0), (125.3, 14.0), (125.3, -14.0), (139.0, 14.0), (139.0, -14.0), (114.0, 0.0), (119.0, 0.0)]
for n in ('efD', 'efD_edit', 'efD_restore', 'endframe78_new', 'endframe78_old', 'endframe78_existing', 'efB'):
    m = trimesh.load(f'{O}/{n}.stl')
    print(n, 'wt', m.is_watertight, 'vol', round(float(m.volume), 1), 'xmin', round(float(m.bounds[0][0]), 2), 'bodies', len(m.split(only_watertight=False)))
    if n in ('efD', 'endframe78_new', 'efB', 'efD_edit'): print('   rays (x,y): z hits', holes(m, P))

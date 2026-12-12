import trimesh, numpy as np
for f in ('out_A_Hood.stl',):
    m = trimesh.load(f)
    for x in (95., 99.5):
        s = m.section([1, 0, 0], [x, 0, 0]); V = s.vertices
        for z in (40, 45, 47, 49, 52, 60):
            sel = V[np.abs(V[:, 2] - z) < 1.]
            print(f, x, z, round(float(np.abs(sel[:, 1]).max()), 1) if len(sel) else None)
    sel = m.vertices[(m.vertices[:, 0] > 97) & (np.abs(m.vertices[:, 1]) > 78) & (m.vertices[:, 2] > 40) & (m.vertices[:, 2] < 52)]
    print(np.round(sel[:10], 1))

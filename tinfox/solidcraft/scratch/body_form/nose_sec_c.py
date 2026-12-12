import numpy as np, trimesh
m = trimesh.load('out_C_Nose.stl')
for x in (230, 240, 250, 255, 260, 264):
    s = trimesh.intersections.mesh_plane(m, [1, 0, 0], [x, 0, 0]).reshape(-1, 3)
    out = []
    for z in (64, 70, 76, 82, 88, 94, 100, 104, 108, 112):
        q = s[np.abs(s[:, 2] - z) < 1.5]
        out.append('%d:%s' % (z, round(float(np.abs(q[:, 1]).max()), 1) if len(q) else '-'))
    print(x, ' '.join(out))

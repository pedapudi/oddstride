"""Axial planar faces of a motor mesh: z, area and radial extent of facets whose normal is along the axis."""
import sys, numpy as np, trimesh
m = trimesh.load(sys.argv[1]); n = m.face_normals; c = m.triangles_center; a = m.area_faces
for sgn in (-1, 1):
    s = n[:, 2]*sgn > 0.999
    zs = np.round(c[s, 2], 2); r = np.hypot(c[s, 0], c[s, 1])
    print('normal', '+Z' if sgn > 0 else '-Z')
    for z in np.unique(zs):
        k = zs == z
        if a[s][k].sum() > 20:
            print('  z %7.2f  area %8.1f  r %5.1f..%5.1f' % (z, a[s][k].sum(), r[k].min(), r[k].max()))

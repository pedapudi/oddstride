import numpy as np, trimesh, sys
m = trimesh.load(sys.argv[1]); c = m.triangles_center; n = m.face_normals; a = m.area_faces
s = (c[:,1] > 20) & (c[:,2] > 33.1)
for lab, k in (('normal +y', n[:,1] > .99), ('normal -y', n[:,1] < -.99), ('normal +z', n[:,2] > .99), ('normal -z', n[:,2] < -.99), ('normal +x', n[:,0] > .99), ('normal -x', n[:,0] < -.99)):
    q = s & k
    ys = np.round(c[q,1], 1)
    for y in np.unique(ys):
        kk = q & (np.round(c[:,1],1) == y)
        if a[kk].sum() > 3: print(lab, 'y %.1f area %.1f x %.1f..%.1f z %.1f..%.1f' % (y, a[kk].sum(), c[kk,0].min(), c[kk,0].max(), c[kk,2].min(), c[kk,2].max()))

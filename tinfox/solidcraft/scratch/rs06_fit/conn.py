import numpy as np, trimesh, sys
m = trimesh.load(sys.argv[1]); P, _ = trimesh.sample.sample_surface_even(m, 600000)
r = np.hypot(P[:,0], P[:,1])
for lab, s in (('+y flat', P[:,1] > 28.5), ('-y flat', P[:,1] < -28.5)):
    q = P[s & (P[:,2] > 33.2) & (r < 36)]
    print(lab, 'n', len(q), 'x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f' % (q[:,0].min(), q[:,0].max(), q[:,1].min(), q[:,1].max(), q[:,2].min(), q[:,2].max()))
# cap flats: y extent of the rear cap at z 45
q = P[(P[:,2] > 44) & (P[:,2] < 46)]; print('cap at z45: y %.2f..%.2f x %.2f..%.2f' % (q[:,1].min(), q[:,1].max(), q[:,0].min(), q[:,0].max()))
# the -x bump
q = P[(P[:,0] < -41.2)]; print('-x bump: x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f' % (q[:,0].min(), q[:,0].max(), q[:,1].min(), q[:,1].max(), q[:,2].min(), q[:,2].max()))
# screw heads behind the rear shoulder
q = P[(P[:,2] > 33.2) & (r > 36)]; a = np.degrees(np.arctan2(q[:,1], q[:,0])) % 360
print('behind shoulder r>36: z %.1f..%.1f r %.1f..%.1f angles' % (q[:,2].min(), q[:,2].max(), np.hypot(q[:,0],q[:,1]).min(), np.hypot(q[:,0],q[:,1]).max()), np.unique(np.round(a/5)*5))
# lugs: angular width at r 43
q = P[(P[:,2] > 5) & (P[:,2] < 25) & (r > 42.5)]; a = np.degrees(np.arctan2(q[:,1], q[:,0])) % 360
h = np.histogram(a, bins=360, range=(0,360))[0] > 0; print('lug sectors at r>42.5 (deg):', [i for i in range(360) if h[i] and not h[i-1]], [i for i in range(360) if h[i] and not h[(i+1)%360]])

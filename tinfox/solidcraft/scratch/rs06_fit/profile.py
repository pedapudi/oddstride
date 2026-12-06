"""Radial profile of a motor mesh about its axis: max radius per axial slab and the angular sectors that stand out.
usage: profile.py mesh.stl [axis z] -- prints z, r_max, r at 5th percentile of the outer skin"""
import sys, numpy as np, trimesh
m = trimesh.load(sys.argv[1]); P, _ = trimesh.sample.sample_surface_even(m, 400000); P = np.vstack([P, m.vertices])
r = np.hypot(P[:, 0], P[:, 1]); th = np.degrees(np.arctan2(P[:, 1], P[:, 0])) % 360
print('bbox', m.bounds.round(2).tolist(), 'volume', round(m.volume))
for z0 in np.arange(np.floor(P[:, 2].min()), P[:, 2].max(), 1.0):
    s = (P[:, 2] >= z0) & (P[:, 2] < z0+1)
    if not s.any(): continue
    rs = r[s]; ts = th[s]
    # radius of the body proper: the max radius over 36 sectors, then median of the sector maxima
    sec = np.array([rs[(ts >= a) & (ts < a+10)].max() if ((ts >= a) & (ts < a+10)).any() else 0 for a in range(0, 360, 10)])
    hi = [a for a, v in zip(range(0, 360, 10), sec) if v > np.median(sec)+1.0]
    print('z %5.1f..%5.1f  rmax %5.2f  median sector %5.2f  min sector %5.2f  proud sectors %s' % (z0, z0+1, rs.max(), np.median(sec), sec.min(), hi))

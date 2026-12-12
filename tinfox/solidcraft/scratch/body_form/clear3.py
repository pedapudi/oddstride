"""Swept clearance of the exterior skin to all four legs over continuous roll between the hard stops (default
inward -45, outward +60; positive = outward splay), all postures of the motion set, roll_y 78.
usage: clear.py skin.stl [lo hi]"""
import sys, numpy as np, trimesh
from sweptdist3 import swept
lo, hi = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (-45., 60.)
m = trimesh.load(sys.argv[1]); P, _ = trimesh.sample.sample_surface_even(m, 60000)
P = np.vstack([P, m.vertices])
w = dict(fold=(lo, hi), full=(lo, hi))
d = np.minimum(swept(P, 78., ('FL', 'FR'), **w), swept(P, 78., ('RL', 'RR'), **w))
i = np.argsort(d)[:12]
print('roll %g..%g: min %.2f mm; points < 5.25: %d of %d' % (lo, hi, d.min(), (d < 5.25).sum(), len(d)))
for k in i: print(np.round(P[k], 1), round(d[k], 2))

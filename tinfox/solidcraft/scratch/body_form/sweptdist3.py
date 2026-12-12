"""Parallel drop-in for sweptdist2.swept: same arguments and result, roll steps split across processes.
Each worker builds its KD-trees once (fork shares the loaded clouds)."""
import os, numpy as np
from concurrent.futures import ProcessPoolExecutor
import sweptdist2 as s2
s2._c = {k: s2._c[k] for k in s2._c.files}  # materialise before fork: a shared npz handle corrupts reads
def _job(a):
    P, ry, leg, kind, rhos = a
    sy = 1 if leg[1] == 'L' else -1; u = sy*P[:, 1]-ry; v = P[:, 2]; d = np.full(len(P), np.inf); T = s2._tree(f'{leg}_{kind}')
    for rho in rhos:
        t = np.radians(rho); c, s = np.cos(t), np.sin(t)
        d = np.minimum(d, T.query(np.c_[P[:, 0], sy*(c*u+s*v+68), -s*u+c*v], distance_upper_bound=40)[0])
    return d
def swept(P, ry=78., legs=('FL', 'FR'), fold=(-62., 62.), full=(-62., 62.), step=1.0, workers=None):
    P = np.asarray(P, float); n = workers or min(20, os.cpu_count() or 4); jobs = []
    for leg in legs:
        for kind, (lo, hi) in (('open', full), ('fold', fold)):
            r = np.arange(lo, hi+1e-9, step)
            jobs += [(P, ry, leg, kind, c) for c in np.array_split(r, max(1, n//(2*len(legs))))]
    with ProcessPoolExecutor(n) as ex: return np.minimum.reduce(list(ex.map(_job, jobs)))

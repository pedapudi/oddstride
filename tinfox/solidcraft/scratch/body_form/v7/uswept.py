"""Union swept distance: RS02 (cloud2.npz) and RS06 (rs06_fit/cloud/cloud_rs06.npz) leg clouds, each swept over
continuous roll between the hard stops at all motion-set postures (sweptdist2 method, roll_y 78), min of the two.
Body point P -> carrier frame: u = sy*Py - ry, v = Pz, rotated by -rho; clouds carry the roll axis at y 68."""
import os, numpy as np
from scipy.spatial import cKDTree
from concurrent.futures import ProcessPoolExecutor
H = '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/'
CLOUDS = {'RS02': H + 'body_form/cloud2.npz', 'RS06': H + 'rs06_fit/cloud/cloud_rs06.npz'}
_C = {n: {k: v for k, v in np.load(p).items()} for n, p in CLOUDS.items()}
_T = {}
def tree(n, k):
    if (n, k) not in _T: _T[n, k] = cKDTree(_C[n][k].astype(float))
    return _T[n, k]
def _job(a):
    P, ry, n, leg, kind, rhos = a
    sy = 1 if leg[1] == 'L' else -1; u = sy*P[:, 1]-ry; v = P[:, 2]; d = np.full(len(P), np.inf); T = tree(n, f'{leg}_{kind}')
    for rho in rhos:
        t = np.radians(rho); c, s = np.cos(t), np.sin(t)
        d = np.minimum(d, T.query(np.c_[P[:, 0], sy*(c*u+s*v+68), -s*u+c*v], distance_upper_bound=40)[0])
    return d
def swept(P, ry=78., lo=-45., hi=60., models=('RS02', 'RS06'), legs=('FL', 'FR', 'RL', 'RR'), step=1.0, workers=6, per_model=False):
    P = np.asarray(P, float); jobs = []
    r = np.arange(lo, hi+1e-9, step)
    for n in models:
        for leg in legs:
            for kind in ('open', 'fold'):
                jobs += [(P, ry, n, leg, kind, c) for c in np.array_split(r, 3)]
    with ProcessPoolExecutor(workers) as ex: res = list(ex.map(_job, jobs))
    k = len(res) // len(models)
    out = {n: np.minimum.reduce(res[i*k:(i+1)*k]) for i, n in enumerate(models)}
    return out if per_model else np.minimum.reduce(list(out.values()))

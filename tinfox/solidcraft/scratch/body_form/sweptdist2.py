"""Roll-swept distance with folded (knee < -120) and open postures held in separate clouds; both sweep the full roll range by default.
Positive roll splays the leg outward (checked: FL foot +112 mm Y at roll +25), the same sense as rho here."""
import numpy as np
from scipy.spatial import cKDTree
_c = np.load('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/cloud2.npz'); _T = {}
def _tree(k):
    if k not in _T: _T[k] = cKDTree(_c[k].astype(float))
    return _T[k]
def swept(P, ry=78., legs=('FL', 'FR'), fold=(-62., 62.), full=(-62., 62.), step=1.0):
    P = np.asarray(P, float); d = np.full(len(P), np.inf)
    for leg in legs:
        sy = 1 if leg[1] == 'L' else -1; u = sy*P[:, 1]-ry; v = P[:, 2]
        for kind, (lo, hi) in (('open', full), ('fold', fold)):
            for rho in np.arange(lo, hi+1e-9, step):
                t = np.radians(rho); c, s = np.cos(t), np.sin(t)
                Q = np.c_[P[:, 0], sy*(c*u+s*v+68), -s*u+c*v]
                d = np.minimum(d, _tree(f'{leg}_{kind}').query(Q, distance_upper_bound=40)[0])
    return d

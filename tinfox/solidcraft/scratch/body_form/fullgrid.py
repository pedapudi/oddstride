"""Full joint-space check: every hip (-90..200, 5 deg) and knee (-156..-48, 4 deg) posture, each swept through the
roll hard stops +-62 (1 deg), against the body skins (Hood, Pan, Nose) and the camera reserve. FL and RL only; the
body is mirror-symmetric in Y so FR and RR give the same distances. Postures are streamed into carrier-frame voxel
clouds (1 mm), one cloud per hip band, so the result says which hip range reaches the body."""
import numpy as np, json, trimesh
from scipy.spatial import cKDTree
from common import *
kin, meshes = kinematics()
rng = np.random.default_rng(3)
def samples(V, F, dens=0.6):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    area = .5*np.linalg.norm(np.cross(b-a, c-a), axis=1); n = rng.poisson(area*dens); i = np.repeat(np.arange(len(F)), n)
    u, v = rng.random(len(i)), rng.random(len(i)); m = u+v > 1; u[m], v[m] = 1-u[m], 1-v[m]
    return np.vstack([V, a[i]+u[:, None]*(b-a)[i]+v[:, None]*(c-a)[i]])
BANDS = [(-90, -60), (-60, -30), (-30, 0), (0, 30), (30, 60), (60, 90), (90, 120), (120, 150), (150, 200)]
HIPS = np.arange(-90, 200.1, 5.); import sys
KNEES = np.arange(-156, -119.9, 4.) if 'fold' in sys.argv else np.arange(-156, -47.9, 4.)
TAG = 'fold' if 'fold' in sys.argv else 'all'
RLO, RHI = -45., 60.   # hard stops: inward -45, outward +60
skin = {}
import os
SK = os.environ.get('SKINS', 'A:Hood,Pan,Nose,CameraReserve'); V_, NAMES = SK.split(':')
for n in NAMES.split(','):
    m = trimesh.load(f'out_{V_}_{n}.stl'); P, _ = trimesh.sample.sample_surface_even(m, 25000); skin[n] = np.vstack([P, m.vertices])
res = {}
for leg in (('FL', 'RL') if TAG == 'all' else ('FL', 'RL')):
    car = [o for o in kin.occ if kin.occ[o] == f'{leg}_carrier:1'][0]
    grp = {}
    for nm, (o, V, F) in meshes.items():
        if kin.occ[o].startswith(leg + '_'): grp.setdefault(o, []).append(samples(V, F))
    grp = {o: np.vstack(p) for o, p in grp.items()}
    for lo, hi in BANDS:
        g = np.zeros((700, 330, 700), bool)          # X -350..350, Y(out) -130..200, Z -350..350
        for h in HIPS[(HIPS >= lo) & (HIPS < hi + (1 if hi == 200 else 0))]:
            for k in KNEES:
                D = kin.deltas({leg: kin.sc_values(leg, (0, h, k))}); Tc = D[car]
                for o, P in grp.items():
                    T = D[o]; Q = P @ T[:3, :3].T + T[:3, 3]; Pc = (Q - Tc[:3, 3]) @ Tc[:3, :3]
                    i = np.round(np.c_[Pc[:, 0] + 350, (1 if leg[1] == 'L' else -1) * Pc[:, 1] + 130, Pc[:, 2] + 350]).astype(int)
                    mk = ((i >= 0) & (i < g.shape)).all(1); i = i[mk]; g[i[:, 0], i[:, 1], i[:, 2]] = True
        C = np.argwhere(g).astype(float) - [350, 130, 350]; del g
        tree = cKDTree(C)
        for n, P in skin.items():
            u = P[:, 1] - 78.; v = P[:, 2]; d = np.full(len(P), np.inf); arg = np.zeros(len(P))
            for rho in np.arange(RLO, RHI + 0.1, 1.):
                t = np.radians(rho); c, s = np.cos(t), np.sin(t)
                Q = np.c_[P[:, 0], c*u + s*v + 68, -s*u + c*v]
                dd = tree.query(Q, distance_upper_bound=12)[0]; b = dd < d; d[b] = dd[b]; arg[b] = rho
            j = int(np.argmin(d)); key = f'{leg} hip {lo}..{hi} {n}'
            res[key] = dict(min_mm=round(float(d[j]), 2) if np.isfinite(d[j]) else '>12', at=np.round(P[j], 1).tolist(),
                            roll=float(arg[j]), under_5_25=int((d < 5.25).sum()), under_0=int((d < 0.7).sum()))
            print(key, res[key], flush=True)
        del tree, C
json.dump(res, open(f'fullgrid_{TAG}_{V_}.json', 'w'), indent=1)

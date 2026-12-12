"""Hip-pitch hard-stop finder (v4 skins, front legs; rear skins unchanged from v3). For each hip angle (1 deg) near the working-range ends, the folded-knee leg
(knee -156..-120, 6 deg) is swept through roll -45..+60 (2 deg) against every skin; prints the minimum distance and
the roll range that keeps 5.25 mm. A stop is safe where every roll keeps the guard with the knee folded."""
import numpy as np, json, trimesh, os, sys
from scipy.spatial import cKDTree
from common import *
kin, meshes = kinematics()
rng = np.random.default_rng(3)
def samples(V, F, dens=0.6):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    area = .5*np.linalg.norm(np.cross(b-a, c-a), axis=1); n = rng.poisson(area*dens); i = np.repeat(np.arange(len(F)), n)
    u, v = rng.random(len(i)), rng.random(len(i)); m = u+v > 1; u[m], v[m] = 1-u[m], 1-v[m]
    return np.vstack([V, a[i]+u[:, None]*(b-a)[i]+v[:, None]*(c-a)[i]])
KNEES = np.arange(-156, -119.9, 6.)
skin = []
for n in ('Crown', 'Band', 'Nose', 'NoseKeel', 'Visor', 'SensorPlate', 'CameraReserve'):
    m = trimesh.load(f'out_C_{n}.stl'); P, _ = trimesh.sample.sample_surface_even(m, 8000); skin.append(P)
P = np.vstack(skin); u0 = P[:, 1] - 78.; v0 = P[:, 2]
SCAN = {'FL': list(range(-94, -79, 2)) + list(range(76, 89, 2))}
res = {}
for leg, hips in SCAN.items():
    car = [o for o in kin.occ if kin.occ[o] == f'{leg}_carrier:1'][0]
    grp = {}
    for nm, (o, V, F) in meshes.items():
        if kin.occ[o].startswith(leg + '_'): grp.setdefault(o, []).append(samples(V, F))
    grp = {o: np.vstack(p) for o, p in grp.items()}
    for h in hips:
        C = []
        for k in KNEES:
            D = kin.deltas({leg: kin.sc_values(leg, (0, h, k))}); Tc = D[car]
            for o, Q0 in grp.items():
                T = D[o]; Q = Q0 @ T[:3, :3].T + T[:3, 3]; C.append((Q - Tc[:3, 3]) @ Tc[:3, :3])
        C = np.vstack(C); tree = cKDTree(np.round(C))
        per = []
        for rho in range(-45, 61, 2):
            t = np.radians(rho); c, s = np.cos(t), np.sin(t)
            Q = np.c_[P[:, 0], c*u0 + s*v0 + 68, -s*u0 + c*v0]   # skin into the carrier frame (kinematic world roll axis Y 68)
            per.append(float(tree.query(Q, distance_upper_bound=12)[0].min()))
        per = np.array(per); bad = [r for r, d in zip(range(-45, 61, 2), per) if d < 5.25]
        res[f'{leg} {h}'] = dict(min=round(float(per.min()), 2), at_roll=2 * int(np.argmin(per)) - 45, bad_rolls=[min(bad), max(bad)] if bad else None)
        print(leg, h, res[f'{leg} {h}'], flush=True)
json.dump(res, open('stops_C.json', 'w'), indent=1)

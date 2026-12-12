"""Carrier-frame clouds split by knee: 'fold' = postures with knee < -120 (tuck included), 'open' = the rest.
Same sampling as cloud.py. Lets the swept distance use a separate roll window for folded legs."""
import numpy as np, json
from common import *
kin, meshes = kinematics()
rng = np.random.default_rng(2)
def samples(V, F, dens=1.2):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    area = .5*np.linalg.norm(np.cross(b-a, c-a), axis=1); n = rng.poisson(area*dens); i = np.repeat(np.arange(len(F)), n)
    u, v = rng.random(len(i)), rng.random(len(i)); m = u+v > 1; u[m], v[m] = 1-u[m], 1-v[m]
    return np.vstack([V, a[i]+u[:, None]*(b-a)[i]+v[:, None]*(c-a)[i]])
rows = json.loads((ROOT/'checks/fastcheck-sweep-asm_lite_p1.json').read_text())['rows']; stand = rows[0]['joints_deg']
states = [{l: (0, stand[l][1], stand[l][2]) for l in kin.legs}, {l: (-62, 80, -150) for l in kin.legs}]
states += [r['joints_deg'] for r in json.loads((ROOT/'scratch/sweepD/joint_range.json').read_text())['poses']]
# sign check: positive kinematic roll must move the standing foot outward (+Y on the left)
foot = [o for o in kin.occ if kin.occ[o].startswith('FL_') and 'foot' in kin.occ[o].lower()]
if foot:
    y = [kin.deltas({'FL': kin.sc_values('FL', (r, stand['FL'][1], stand['FL'][2]))})[foot[0]][1, 3] for r in (0, 25)]
    print('FL foot Y at roll 0 / +25:', [round(v, 1) for v in y], flush=True)
out = {}
for leg in ('FL', 'FR', 'RL', 'RR'):
    car = [o for o in kin.occ if kin.occ[o] == f'{leg}_carrier:1'][0]
    grp = {}
    for n, (o, V, F) in meshes.items():
        if kin.occ[o].startswith(leg+'_'): grp.setdefault(o, []).append(samples(V, F))
    grp = {o: np.vstack(p) for o, p in grp.items()}
    sx = 1 if leg[0] == 'F' else -1; sy = 1 if leg[1] == 'L' else -1
    G = {k: np.zeros((320, 330, 400), bool) for k in ('fold', 'open')}
    for s in states:
        r, h, k = s[leg]; q = {leg: kin.clamp(leg, kin.sc_values(leg, (r, h, k)))[0]}
        D = kin.deltas(q); Tc = D[car]; g = G['fold' if k < -120 else 'open']
        for o, P in grp.items():
            T = D[o]; Q = P@T[:3, :3].T+T[:3, 3]; Pc = (Q-Tc[:3, 3])@Tc[:3, :3]
            i = np.round(np.c_[sx*Pc[:, 0]+20, sy*Pc[:, 1]+130, Pc[:, 2]+200]).astype(int)
            m = ((i >= 0) & (i < g.shape)).all(1); i = i[m]; g[i[:, 0], i[:, 1], i[:, 2]] = True
    for kk, g in G.items():
        idx = np.argwhere(g); out[f'{leg}_{kk}'] = np.c_[sx*(idx[:, 0]-20), sy*(idx[:, 1]-130), idx[:, 2]-200].astype(np.int16)
        print(leg, kk, len(idx), flush=True)
np.savez_compressed(HERE/'cloud2.npz', **out)

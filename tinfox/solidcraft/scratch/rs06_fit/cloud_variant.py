"""Carrier-frame leg clouds for a motor-complex variant, the same method and sampling as
scratch/body_form/cloud2.py (fold = knee < -120 incl. the tuck, open = the rest; stand, tuck and the
701-pose motion set), but the leg meshes come from the variant's four-leg assembly instead of REF_ASM.
usage: cloud_variant.py ASM.sc OUT.npz LIMBS_DIR"""
import sys, json, numpy as np, pathlib
sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form')
import common
asm, out_npz, limbs = map(pathlib.Path, sys.argv[1:4])
common.REF_ASM = asm
limbs.mkdir(parents=True, exist_ok=True)
# common.kinematics() exports into HERE/'limbs'; point HERE at a private folder whose 'limbs' is ours
work = limbs.parent; common.HERE = work
common.ENV = {**common.ENV, **{k: str(work) for k in ('XDG_CACHE_HOME', 'XDG_RUNTIME_DIR', 'TMPDIR', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'XDG_STATE_HOME')}}
if limbs.name != 'limbs': raise SystemExit('LIMBS_DIR must be named limbs')
kin, meshes = common.kinematics()
rng = np.random.default_rng(2)
def samples(V, F, dens=1.2):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    area = .5*np.linalg.norm(np.cross(b-a, c-a), axis=1); n = rng.poisson(area*dens); i = np.repeat(np.arange(len(F)), n)
    u, v = rng.random(len(i)), rng.random(len(i)); m = u+v > 1; u[m], v[m] = 1-u[m], 1-v[m]
    return np.vstack([V, a[i]+u[:, None]*(b-a)[i]+v[:, None]*(c-a)[i]])
ROOT = common.ROOT
rows = json.loads((ROOT/'checks/fastcheck-sweep-asm_lite_p1.json').read_text())['rows']; stand = rows[0]['joints_deg']
states = [{l: (0, stand[l][1], stand[l][2]) for l in kin.legs}, {l: (-62, 80, -150) for l in kin.legs}]
states += [r['joints_deg'] for r in json.loads((ROOT/'scratch/sweepD/joint_range.json').read_text())['poses']]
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
np.savez_compressed(out_npz, **out)

"""Static stand interference, power-off settled rest (roll +29, hip +64, knee -154: settle_v5q.json) and the belly plane
for the v6 concepts. Legs from the shared meshes (roll_y 68 world, shifted +10 in Y as settle_v5q.py)."""
import sys, json, numpy as np, fcl, trimesh
import os; os.chdir('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form'); sys.path.insert(0, os.getcwd())
from common import *
kin, meshes = kinematics()
def obj(V_, F_):
    m = fcl.BVHModel(); m.beginModel(len(V_), len(F_)); m.addSubModel(np.asarray(V_, float), np.asarray(F_, np.int32)); m.endModel()
    return fcl.CollisionObject(m, fcl.Transform())
out = {}
for k in sys.argv[1:] or 'ABC':
    names = ('Shell', 'Belly') if k == 'A' else ('Crown', 'Band')
    SK = {}; zmin = 1e9
    for n in names + ('Keel', 'Visor'):
        m = trimesh.load(f'v6/out_{k}_{n}.stl'); SK[n] = obj(m.vertices, m.faces); zmin = min(zmin, m.bounds[0][2])
    res = dict(skin_lowest_z=round(float(zmin), 2))
    for pose, q in (('stand', None), ('rest', (29., 64., -154.))):
        best = (1e9, None); low = 1e9
        for l in ('FL', 'FR', 'RL', 'RR'):
            if q is None:
                rows = json.loads((ROOT / 'checks/fastcheck-sweep-asm_lite_p1.json').read_text())['rows']
                st = rows[0]['joints_deg'][l]; vals = kin.sc_values(l, (0, st[1], st[2]))
            else: vals = kin.sc_values(l, q)
            D = kin.deltas({l: vals})
            for nm, (o, V_, F_) in meshes.items():
                if not kin.occ[o].startswith(l + '_'): continue
                M = D[o].copy(); M[1, 3] += 10 if l[1] == 'L' else -10
                Q = V_ @ M[:3, :3].T + M[:3, 3]; low = min(low, Q[:, 2].min())
                ob = obj(Q, F_)
                for s_, so in SK.items():
                    r = fcl.DistanceResult(); d = fcl.distance(ob, so, fcl.DistanceRequest(), r)
                    if d < best[0]: best = (round(float(d), 2), (l, nm, s_))
        res[pose] = dict(min_leg_to_skin=best, lowest_leg_z=round(float(low), 1))
    out[k] = res; print(k, res, flush=True)
json.dump(out, open('v6/checks_v6.json', 'w'), indent=1)

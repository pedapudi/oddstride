"""v7 gate checks on the exported bodies (out/*.stl): union swept clearance (RS02 + RS06 clouds, roll -45..+60, guard
5.25) per body, static stand and power-off rest distances (fcl, legs at roll_y 78 as settle_v5q.py), watertightness.
Writes checks_v7.json and the merged skin out/skin_v7.stl for checks/motor_complex.py."""
import sys, os, json, glob, numpy as np, trimesh, fcl
os.chdir('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form'); sys.path.insert(0, os.getcwd()); sys.path.insert(0, 'v7')
from common import *
import uswept
EXT = ['CrownFrontLight', 'BayLid', 'BellyPan', 'CrownFront_1', 'CrownFront_2', 'HeadShell', 'VisorPane',
       'L2HeadBase', 'L2HeadWindow', 'C1SideBase', 'C1SideRotor']
M = {n: trimesh.load(f'v7/out/{n}.stl') for n in EXT}
trimesh.util.concatenate([M[n] for n in EXT[:7]]).export('v7/out/skin_v7.stl')
res = {'watertight': {n: bool(m.is_watertight) for n, m in M.items()}}
sw = {}
for n, m in M.items():
    P, _ = trimesh.sample.sample_surface_even(m, 20000); P = np.vstack([P, m.vertices])
    d = uswept.swept(P, per_model=True)
    sw[n] = {k: round(float(v.min()), 2) for k, v in d.items()}
    i = int(np.argmin(np.minimum(d['RS02'], d['RS06']))); sw[n]['at'] = [round(float(x), 1) for x in P[i]]
    print(n, sw[n], flush=True)
res['swept'] = sw
kin, meshes = kinematics()
def obj(V_, F_):
    m = fcl.BVHModel(); m.beginModel(len(V_), len(F_)); m.addSubModel(np.asarray(V_, float), np.asarray(F_, np.int32)); m.endModel()
    return fcl.CollisionObject(m, fcl.Transform())
SK = {n: obj(m.vertices, m.faces) for n, m in M.items()}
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
            T_ = D[o].copy(); T_[1, 3] += 10 if l[1] == 'L' else -10
            Q = V_ @ T_[:3, :3].T + T_[:3, 3]; low = min(low, Q[:, 2].min())
            ob = obj(Q, F_)
            for s_, so in SK.items():
                r = fcl.DistanceResult(); d = fcl.distance(ob, so, fcl.DistanceRequest(), r)
                if d < best[0]: best = (round(float(d), 2), (l, nm, s_))
    res[pose] = dict(min_leg_to_body=best, lowest_leg_z=round(float(low), 1), body_lowest_z=round(float(M['BellyPan'].bounds[0][2]), 2))
    print(pose, res[pose], flush=True)
json.dump(res, open('v7/checks_v7.json', 'w'), indent=1)

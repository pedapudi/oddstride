"""Power-off rest poses at roll_y 78: belly rest (roll +60 outward, hip 80, knee -154 stop) and sphinx (roll +40,
thighs horizontal: front forward, rear back; knee -154). Ground = belly contact plane Z -62.2. Reports each leg's
lowest point, leg-to-skin distances (fcl) and the SolidCraft joint values for the render."""
import numpy as np, trimesh, fcl, json
from common import *
kin, meshes = kinematics()
def obj(V, F):
    m = fcl.BVHModel(); m.beginModel(len(V), len(F)); m.addSubModel(np.asarray(V, float), np.asarray(F, np.int32)); m.endModel()
    return fcl.CollisionObject(m, fcl.Transform())
import os
SK = os.environ.get('SKINS', 'A:Hood,Pan,Nose,CameraReserve'); V_, NAMES = SK.split(':')
skins = {n: obj(*(lambda m: (m.vertices, m.faces))(trimesh.load(f'out_{V_}_{n}.stl'))) for n in NAMES.split(',')}
_f = trimesh.load('out_frame_trim.stl')
skins['FrameF'] = obj(_f.vertices, _f.faces); skins['FrameR'] = obj(_f.vertices * [-1, -1, 1], _f.faces[:, ::-1])
GROUND = -63.2   # wear-strip contact plane
out = {}
for name in ('belly', 'sphinx'):
    res = {}
    for l in kin.legs:
        if name == 'belly': q = (60, 80, -154)
        else:
            # thigh horizontal: the hip value that puts the knee axis at hip height (hip 0 hangs the thigh straight
            # down, so +-90); take the one that carries the knee outboard (front legs forward, rear legs back)
            kj = kin.J[f'{l}_knee']
            k_ref = np.array([*kj['origin'], 1.])
            best = None
            for h in (-90, 90):
                D = kin.deltas({l: kin.sc_values(l, (40, h, -154))})
                k = D[kj['a']] @ k_ref
                fwd = k[0] * (1 if l[0] == 'F' else -1)
                if best is None or fwd > best[0]: best = (fwd, h, round(float(k[2]), 1))
            q = (40, best[1], -154)
        D = kin.deltas({l: kin.sc_values(l, q)})
        low, dmin = 1e9, {}
        for nm, (o, V, F) in meshes.items():
            if not kin.occ[o].startswith(l + '_'): continue
            M = D[o].copy(); M[1, 3] += 10 * (1 if l[1] == 'L' else -1)
            Q = V @ M[:3, :3].T + M[:3, 3]; low = min(low, Q[:, 2].min())
            ob = obj(V, F); ob.setTransform(fcl.Transform(M[:3, :3], M[:3, 3]))
            for s, so in skins.items():
                if s.startswith('Frame') and ('carrier' in kin.occ[o] or s[-1] != l[0]): continue
                r = fcl.DistanceResult(); d = fcl.distance(ob, so, fcl.DistanceRequest(), r)
                dmin[s] = min(dmin.get(s, 1e9), round(float(d), 2))
        res[l] = dict(q=q, knee_axis_z=(best[2] if name == 'sphinx' else None), sc=[round(float(v), 3) for v in kin.sc_values(l, q)], lowest_z=round(float(low), 1),
                      above_ground=round(float(low - GROUND), 1), skin_mm=dmin)
        print(name, l, res[l], flush=True)
    out[name] = res
json.dump(out, open(f'rest_{V_}.json', 'w'), indent=1)

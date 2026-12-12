"""Belly rest, power off (RS02 backdrives, no brake): gravity moments as -dPE/dq in the robot convention (+roll outward,
hip, knee values as driven), then the settled pose = minimum leg potential energy over roll/hip/knee subject to the
hard stops (roll <= +60 outward, knee >= -154... knee range -156..-48) and no leg point below the ground plane Z -63.2.
Link masses and centres of mass from the MJCF; leg surfaces from the SolidCraft meshes. FL and RL (FR, RR mirror)."""
import numpy as np, json, fcl, trimesh
import belly_v5q_fk as fk
from common import *
kin, meshes = kinematics()
GROUND = -63.2
S = {'FL': dict(roll=1, hip=1, knee=1), 'RL': dict(roll=1, hip=1, knee=1)}
def pe(l, r, h, k):
    q = {f'{l}_roll': np.radians(r * S[l]['roll']), f'{l}_hip': np.radians(h), f'{l}_knee': np.radians(k)}
    return sum(m * 9.81 * c[2] for nm, m, c, ch in fk.links(q) if nm.startswith(l + '_') and ch)
def moments(l, q, e=0.5):
    out = {}
    for i, jn in enumerate(('roll', 'hip', 'knee')):
        a = list(q); b = list(q); a[i] += e; b[i] -= e
        out[jn] = round(-(pe(l, *a) - pe(l, *b)) / np.radians(2 * e), 3)   # N m, + drives the value up
    return out
V = {l: [(o, V_[::3]) for nm, (o, V_, F) in meshes.items() if kin.occ[o].startswith(l + '_')] for l in S}
def lowest(l, q):
    D = kin.deltas({l: kin.sc_values(l, q)}); z = 1e9; arg = None
    for o, P in V[l]:
        M = D[o]; Q = P @ M[:3, :3].T + M[:3, 3]; i = Q[:, 2].argmin()
        if Q[i, 2] < z: z = Q[i, 2]; arg = (kin.occ[o], Q[i].round(1).tolist())
    return z, arg
def obj(V_, F_):
    m = fcl.BVHModel(); m.beginModel(len(V_), len(F_)); m.addSubModel(np.asarray(V_, float), np.asarray(F_, np.int32)); m.endModel()
    return fcl.CollisionObject(m, fcl.Transform())
SK = {n: obj(*(lambda m: (m.vertices, m.faces))(trimesh.load(f'out_V5Q_{n}.stl'))) for n in ('Head', 'Crown', 'Band')}
_f = trimesh.load('out_frame_trim.stl'); SK['FrameF'] = obj(_f.vertices, _f.faces); SK['FrameR'] = obj(_f.vertices * [-1, -1, 1], _f.faces[:, ::-1])
LEG = {l: [(o, nm, obj(V_, F_)) for nm, (o, V_, F_) in meshes.items() if kin.occ[o].startswith(l + '_')] for l in S}
def body_d(l, q):
    D = kin.deltas({l: kin.sc_values(l, q)}); best = (1e9, None)
    for o, nm, ob in LEG[l]:
        M = D[o].copy(); M[1, 3] += 10; ob.setTransform(fcl.Transform(M[:3, :3], M[:3, 3]))
        for s_, so in SK.items():
            if s_.startswith('Frame') and ('carrier' in kin.occ[o] or s_[-1] != l[0]): continue
            r = fcl.DistanceResult(); d = fcl.distance(ob, so, fcl.DistanceRequest(), r)
            if d < best[0]: best = (round(float(d), 2), (nm, s_))
    return best
res = {}
for l in S:
    q0 = (60., 80., -154.); m0 = moments(l, q0)
    G = [(pe(l, r, h, k), (r, h, k)) for r in np.arange(60., -0.1, -1.) for h in np.arange(80., 29.9, -1.) for k in np.arange(-154., -121.9, 2.)]
    G.sort(); n = 0
    for E, q in G:
        n += 1; z, arg = lowest(l, q)
        if z < GROUND - 0.3: continue
        d, who = body_d(l, q)
        if d <= 0: continue
        break
    res[l] = dict(moments_at_rest_Nm=m0, tested=n, pe_drop_J=round(float(pe(l, *q0) - E), 4), settled=[float(v) for v in q],
                  lowest_z=round(float(z), 1), lowest_part=arg, body_min=(d, who), moments_at_settled_Nm=moments(l, q),
                  head_body_band_at_rest=body_d(l, q0))
    print(l, res[l], flush=True)
json.dump(res, open('settle_v5q.json', 'w'), indent=1, default=float)

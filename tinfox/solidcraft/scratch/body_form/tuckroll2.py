"""Continuous-roll tuck: each leg at hip 80, knee -150 with roll swept -62..62 in 2 deg steps (legs at roll_y 78),
against the skins, the reserves and the end frame (as published and trimmed; rear frame = front rotated 180 about Z)."""
import numpy as np, trimesh, fcl, json, sys
VAR, LO, HI = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
from common import *
kin, meshes = kinematics()
def obj(V, F):
    m = fcl.BVHModel(); m.beginModel(len(V), len(F)); m.addSubModel(np.asarray(V, float), np.asarray(F, np.int32)); m.endModel()
    return fcl.CollisionObject(m, fcl.Transform())
T = {}
for n in ('Hood', 'Pan', 'Nose', 'CameraReserve'):
    m = trimesh.load(f'out_{VAR}_{n}.stl'); T[n] = obj(m.vertices, m.faces)
for n, f in (('Frame78', 'out_frame78.stl'), ('FrameTrim', 'out_frame_trim.stl')):
    m = trimesh.load(f); V = m.vertices
    T[n + 'F'] = obj(V, m.faces); T[n + 'R'] = obj(V * [-1, -1, 1], m.faces[:, ::-1])
legs = {}
for nm, (o, V, F) in meshes.items():
    l = kin.occ[o][:2]; legs.setdefault(l, []).append((o, obj(V, F)))
res = {}; bad = {}
for l, items in legs.items():
    for roll in range(LO, HI + 1, 2):
        D = kin.deltas({l: kin.sc_values(l, (roll, 80, -150))})
        for o, ob in items:
            M = D[o].copy(); M[1, 3] += 10 * (1 if l[1] == 'L' else -1)
            ob.setTransform(fcl.Transform(M[:3, :3], M[:3, 3]))
            for n, t in T.items():
                if n.startswith('Frame') and ((n.endswith('F') and l[0] == 'R') or (n.endswith('R') and l[0] == 'F')): continue
                if n.startswith('Frame') and 'carrier' in kin.occ[o]: continue   # the carrier turns in the frame's bearing by design
                r = fcl.DistanceResult(); d = fcl.distance(ob, t, fcl.DistanceRequest(), r)
                k = (l, n)
                if k not in res or d < res[k][0]: res[k] = (round(float(d), 2), roll)
                if n.startswith('Frame') and d < 2: bad.setdefault(k, set()).add(roll)
out = {f'{l} {n}': v for (l, n), v in sorted(res.items())}
for k, v in out.items(): print(k, v)
for k, v in sorted(bad.items()): print('under 2 mm', k, 'rolls', sorted(v))
json.dump(out, open(f'tuckroll_{VAR}.json', 'w'), indent=1)

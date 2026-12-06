import json, sys, trimesh, numpy as np
r = {}
for n in ('L2Head', 'GuardBail', 'HeadShell', 'L2Bracket', 'SensorPlate', 'Neck', 'Hat'):
    m = trimesh.load(f'out/{n}.stl'); r[n] = dict(vol=round(float(m.volume), 1), c=m.center_mass.round(2).tolist(), wt=bool(m.is_watertight))
json.dump(r, open(sys.argv[1], 'w'), indent=0); print(json.dumps(r))

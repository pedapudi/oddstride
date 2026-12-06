import sys, numpy as np, trimesh; sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v7')
import uswept
P = np.array([(95, 99, 44.6), (95, -99, 44.6), (90, 85, 44), (90, 99, 30), (60, 99, 44), (40, 99, 44), (70, 99.5, 49.7)], float)
for legs in (('FL',), ('FR',), ('RL', 'RR')):
    d = uswept.swept(P, per_model=True, legs=legs)
    print(legs, {k: v.round(1).tolist() for k, v in d.items()})
m = trimesh.load('v6/out_B_Band.stl'); print('v6 band bounds', m.bounds.round(1))
sel = m.vertices[(abs(m.vertices[:, 0] - 90) < 6) & (m.vertices[:, 2] > 35) & (m.vertices[:, 2] < 60)]
print('v6 band near X90 Z35-60: max|Y|', abs(sel[:, 1]).max() if len(sel) else None, len(sel))

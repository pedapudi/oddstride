"""which limb body is nearest the swept-clearance minimum point (FR leg, roll -45..60, assembled hip/knee pose;
the thigh head barrel is axisymmetric about the pitch axis, so its distance is pose-independent)"""
import json, sys, numpy as np
sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/checks'); import fastcheck
from scipy.spatial import cKDTree
P = np.array([227.3, -58.5, 68.6]); leg = 'FR'; sy = -1; ry = 78.0
comps, joints = json.load(open('../body_form/limbs/tree.json'))[-2:]
names = {}
for part in comps['components']:
    for o in part['occurrences']:
        if o['parent']: continue
        if o['name'][:3] in ('FL_', 'FR_', 'RL_', 'RR_') and 'rollfixed' not in o['name']:
            for n in part['bodies']: names[n] = o['name']
files = {n: f'../body_form/limbs/{i}.stl' for i, n in enumerate(sorted(names))}
u = sy*P[1] - ry; v = P[2]
for n, occ in names.items():
    if not occ.startswith(leg + '_') or not any(k in occ for k in ('carrier', 'thigh')): continue
    V, F = fastcheck.read_stl(files[n]); T = cKDTree(V); best = (1e9, None)
    for rho in np.arange(-45, 60.01, 0.5):
        t = np.radians(rho); c, s = np.cos(t), np.sin(t)
        q = np.array([P[0], sy*(c*u + s*v + 68), -s*u + c*v]); d = T.query(q)[0]
        best = min(best, (d, rho))
    print(f'{n:28s} {occ:14s} min {best[0]:.2f} mm (vertices) at roll {best[1]}')

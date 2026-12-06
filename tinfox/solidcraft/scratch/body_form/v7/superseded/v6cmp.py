import sys, numpy as np, trimesh; sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v7')
import uswept
for f in ('v6/out_B_Crown.stl', 'v6/out_B_Band.stl', 'out_C_skin.stl'):
    try: m = trimesh.load('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/' + f)
    except Exception as e: print(f, e); continue
    P = m.vertices[(m.vertices[:, 0] > 40) & (m.vertices[:, 0] < 105)]
    if not len(P): print(f, 'none'); continue
    d = uswept.swept(P, per_model=True, step=2.0)
    for k, v in d.items(): i = int(np.argmin(v)); print(f, k, round(float(v[i]), 2), P[i].round(1), 'maxY', round(float(abs(P[:, 1]).max()), 1))

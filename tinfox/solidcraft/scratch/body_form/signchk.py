import numpy as np, json
from common import *
kin, meshes = kinematics()
rows = json.loads((ROOT/'checks/fastcheck-sweep-asm_lite_p1.json').read_text())['rows']; st = rows[0]['joints_deg']
occ = {n: o for n, (o, V, F) in meshes.items() if kin.occ[o].startswith('FL_')}
print(sorted(set(kin.occ[o] for o in occ.values())))
for n, (o, V, F) in meshes.items():
    if kin.occ[o].startswith('FL_') and 'shin' in kin.occ[o].lower():
        for r in (0, 25):
            T = kin.deltas({'FL': kin.sc_values('FL', (r, st['FL'][1], st['FL'][2]))})[o]
            P = V @ T[:3, :3].T + T[:3, 3]; i = P[:, 2].argmin(); print('roll', r, 'lowest shin point', P[i].round(1))
        break

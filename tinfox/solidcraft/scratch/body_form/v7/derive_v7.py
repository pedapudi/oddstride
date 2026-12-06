"""v7 free-space derivations from the union leg cloud (RS02 + RS06), roll -45..+60, guard 5.25.
(1) arch radius about each front roll axis by X: the largest cloud radius that any roll in the range carries into the
    sector above the drum; (2) free half-width ahead of the front legs (fascia box); (3) RS02 vs RS06 per-model numbers."""
import json, numpy as np
from uswept import _C, swept
G = 5.25
out = {}
# (1) radius map. Cloud point (y_c, z_c) about the axis at y 68: u = y_c - 68 (outboard +), angle psi_c; body direction
# psi_b sees psi_c = psi_b - rho, rho in [-45, 60]. Sector over the drum: psi_b 40..180 deg (outboard-up to inboard level).
rad = {}
for n in _C:
    for side in ('FL', 'FR'):
        for kind in ('open', 'fold'):
            Q = _C[n][f'{side}_{kind}'].astype(float); sy = 1 if side[1] == 'L' else -1
            u = sy*Q[:, 1]-68; v = Q[:, 2]; r = np.hypot(u, v); ps = np.degrees(np.arctan2(v, u)); x = Q[:, 0]
            for X in range(100, 300, 4):
                m = np.abs(x - X) <= 3
                for pb in range(40, 181, 10):
                    mm = m & (ps >= pb-60) & (ps <= pb+45)
                    if mm.any():
                        k = (n, X, pb); rad[k] = max(rad.get(k, 0), float(r[mm].max()))
tab = {}
for X in range(100, 300, 4):
    row = {n: {pb: round(rad.get((n, X, pb), 0) + G, 1) for pb in range(40, 181, 20)} for n in _C}
    tab[X] = row
    print(X, 'RS02', list(row['RS02'].values()), ' RS06', list(row['RS06'].values()))
out['arch_radius_plus_guard'] = tab
json.dump(out, open('derive_v7.json', 'w'), indent=1)

#!/usr/bin/env python3
"""Logic board need at lower air speeds, from the board team's own model (no board file is changed).

The board model (electronics/layout/logic/land_thermal.py, as used by inlet_rebase.py) is linear in the sink-plate
temperature: two solves per face coefficient h (plate at air, plate 10 K above air) give every site's rise for
any plate-to-air resistance R. inlet_rebase.py evaluated only h(1.5..3.0 m/s) with the sink at the same speed.
This script adds lower h values so the cooling study can find the speed the board actually needs at the 35 C
envelope, without extrapolating. Output: logic_need.json (per h: site rises at theta_p 0 and 10 K, plate heat,
plate conductance slope, and each site's rating less its junction add).

usage: electronics/tools/.venv/bin/python tinfox/solidcraft/scratch/cooling/logic_need.py
"""
import json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
LOGIC = HERE.parents[3] / 'electronics/layout/logic'
sys.path.insert(0, str(LOGIC))
import airflow as af                      # chdirs to layout/logic
import land_thermal as lt
import buck_thermal as bt
import inlet_rebase as ir                 # same power file and limits as the 35 C re-base
import csv

af.POWER = Path('rebase-checks/power.json')
H = [float(x) for x in sys.argv[1:]] or [round(ir.h_air(v), 2) for v in (0.6, 0.8, 1.0, 1.25, 1.5, 2.0, 3.0)]

parts = {r['ref']: r for r in csv.DictReader(open(af.E / 'logic/parts.csv'))}
b = bt.geometry(af.BOARD)
lim = lt.limits({k: (v.get('mpn') or '') + ' ' + (v.get('value') or '') for k, v in parts.items()})
lim['U_BUCK_5V_BANK1'] = (125, 8.6 * 2.43, 'TPS56C215 psi_JB'); lim['U_BUCK_5V_BANK2'] = (125, 8.6 * 2.81, 'TPS56C215 psi_JB')
M = lt.masks(b); g = lt.g_land(b)[0]
out = dict(source='land_thermal.run via inlet_rebase settings (rebase-checks/power.json)', cases=[])
for h in H:
    t0 = time.time()
    (rA, TA, PA), (rB, TB, PB) = lt.run(h, g, 0.0), lt.run(h, g, 10.0)
    sA, sB = lt.site_temps(TA, M), lt.site_temps(TB, M)
    for k in (0, 1):
        sA[f'U_BUCK_5V_BANK{k+1}'] = rA['banks'][k]['board_rise_K']; sB[f'U_BUCK_5V_BANK{k+1}'] = rB['banks'][k]['board_rise_K']
    sites = {r: dict(cap=round(lim[r][0] - lim[r][1], 3), rise0=round(sA[r], 3), rise10=round(sB[r], 3))
             for r in lim if r in sA}
    out['cases'].append(dict(h=h, plate_W_at_air=round(PA, 4), dW_per_K=round((PA - PB) / 10, 5), sites=sites))
    print(f'h {h}: {time.time() - t0:.0f} s, plate {PA:.2f} W', flush=True)
(HERE / 'logic_need.json').write_text(json.dumps(out, indent=0) + '\n')

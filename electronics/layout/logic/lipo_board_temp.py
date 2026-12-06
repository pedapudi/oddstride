#!/usr/bin/env python3
"""Board-local temperature rise at F_LIPO from the buck_thermal.py sheet model.

Runs buck_thermal.evaluate() (same sources, 50 C reference air, 10 W/m2K per face) on the
current board and reads the hottest 2.5 x 2.5 mm cell around each F_LIPO pad. The rise adds
to the enclosure air (D75: 55 C bound).

usage (from electronics/): tools/.venv/bin/python layout/logic/lipo_board_temp.py [POWER_JSON]
"""
import os, sys
from pathlib import Path
E = Path(__file__).resolve().parents[2]
for p in (E / 'layout/logic', E / 'tools', E / 'logic'):
    sys.path.insert(0, str(p))
os.chdir(E / 'layout/logic')
import numpy as np
import buck_thermal as bt, thermal_sheet as ts

cap = {}
solve = ts.solve_sheet
def wrap(*a, **k):
    cap['r'] = solve(*a, **k)
    return cap['r']
bt.solve_sheet = wrap
board = E / 'tools/out/logic/logic.kicad_pcb'
power = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('acceptance/power.json')
for name, kw in [('open_view', {}), ('budget_efficiency', dict(efficiency=.91)),
                 ('blocked_view', dict(radiation=False)), ('budget_blocked_view', dict(efficiency=.91, radiation=False))]:
    cap.clear()
    r = bt.evaluate(board, power, **kw); T = cap['r'][1]; b = bt.geometry(board)
    rise = []
    for p in b.b.FindFootprintByReference('F_LIPO').Pads():
        ix, iy = int((bt.mm(p.GetPosition().x) - b.x0) / .5), int((bt.mm(p.GetPosition().y) - b.y0) / .5)
        rise.append(round(float(np.nanmax(T[iy - 2:iy + 3, ix - 2:ix + 3])), 1))
    print(f"{name:20s} F_LIPO pad rise {rise} K; at 55 C air {55 + max(rise):.0f} C;"
          f" bank board rise {[k['board_rise_K'] for k in r['banks']]} K; total {r['total_W']:.1f} W")

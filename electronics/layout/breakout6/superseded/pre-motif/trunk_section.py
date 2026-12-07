#!/usr/bin/env python3
"""Narrowest cross-section of the VBUS_MOTOR and PWR_GND main copper (all layers, 2 oz outer 70 um, 1 oz inner 35 um) along x,
with the current that crosses each cut at 30 A continuous (5 A per outlet, taps at the clip _1 / plug ground pins). Also link-pad via counts."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; TOOLS = HERE.parent.parent / 'tools'
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(TOOLS))
from geometry import *
from common import mm, shape, LAYERS
import pcbnew as pcb
from shapely.geometry import LineString
b = pcb.LoadBoard(str(TOOLS / 'out' / 'breakout6' / 'breakout6.kicad_pcb'))
T = {pcb.F_Cu: 0.070, pcb.B_Cu: 0.070, pcb.In1_Cu: 0.035, pcb.In2_Cu: 0.035, pcb.In3_Cu: 0.035, pcb.In4_Cu: 0.035}
geo = {}
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    n = z.GetNetname()
    if n not in ('VBUS_MOTOR', 'PWR_GND'): continue
    for l in z.GetLayerSet().Seq():
        s_ = pcb.SHAPE_POLY_SET(z.GetFilledPolysList(l)); s_.Unfracture(); g = shape(s_)
        geo[(n, l)] = geo.get((n, l), g).union(g) if (n, l) in geo else g
O = outlets()
tap = {'VBUS_MOTOR': sorted(2 * 0 + (clip_xy(o['fuse'], -1)[0]) for o in O.values()), 'PWR_GND': sorted(o['plug'][0] for o in O.values())}
for n in ('VBUS_MOTOR', 'PWR_GND'):
    best = None
    for x in [20.5 + 0.25 * i for i in range(int((W - 22) / 0.25))]:
        cur = 5.0 * sum(1 for t in tap[n] if t > x + 0.5)       # outlets still to be served east of the cut
        if cur == 0: break
        a = 0.0
        for (nn, l), g in geo.items():
            if nn != n: continue
            c = g.intersection(LineString([(x, -1), (x, H + 1)]))
            a += c.length * T[l]
        r = a / cur
        if best is None or r < best[0]: best = (r, x, a, cur)
    print(f'{n}: narrowest per ampere at x {best[1]:.2f}: {best[2]:.2f} mm2 for {best[3]:.0f} A = {best[2]/best[3]*1000:.0f} mm2/kA; 2 oz-equivalent width {best[2]/0.070:.1f} mm')
    # width at the first cut east of the link pads (full 30 A)
for ref in ('P_IN_PLUS', 'P_IN_MINUS', 'P_IN_MINUS_2'):
    f = b.FindFootprintByReference(ref); ps = list(f.Pads())
    print(ref, 'pads', len(ps), 'plated holes', sum(1 for p in ps if p.GetDrillSize().x > 0), 'drills', sorted({round(mm(p.GetDrillSize().x), 2) for p in ps if p.GetDrillSize().x > 0}))

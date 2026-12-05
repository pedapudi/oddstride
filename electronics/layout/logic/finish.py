#!/usr/bin/env python3
"""Scripted fixes on the routed logic board (after route_logic.py, before repair.py).

usage (from electronics/tools): .venv/bin/python ../layout/logic/finish.py
- the In3 12 V band above the bank 2 strip it abuts (priority), bank 2 B.Cu outlet area set to BANK2_B (x 13-43; further west collides with the west-strip signal vias);
- bank 2 bridge: vias between the B.Cu outlet area and the In3 west strip until BANK2_BRIDGE_VIAS
  (9 A x 1.25 margin / 0.5 A per 0.3 mm via = 23, rounded up);
- overlapping same-net zones merged; fill, DRC with parity.
"""
import sys
sys.path.insert(0, '/home/sunil/git/oddstride/electronics/tools'); sys.path.insert(0, '/home/sunil/git/oddstride/electronics/layout/logic')
sys.argv = sys.argv[:1]
import route as R, route_logic as RL
from common import *
from shapely.geometry import Polygon, Point

c = Contract(RL.E/'logic'); b = pcb.LoadBoard(str(c.pcb)); fill(b)
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    if z.GetNetname() == '+12V_LOGIC' and z.IsOnLayer(LAYERS[RL.IN3]): z.SetAssignedPriority(4)
    if z.GetNetname() == '+5V_USBC_BANK2' and z.IsOnLayer(LAYERS[RL.B]) and z.GetAssignedPriority() == 3:
        o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
        for x, y in RL.BANK2_B: o.Append(nm(x), nm(y))
eng = R.Engine(c, b)
for l, poly in RL.TRACK_KEEPOUT: eng.poly(Polygon(poly), -1, l, 0, kind=4)
for z in b.Zones():   # filled copper of other nets is an obstacle for a through via
    if z.GetIsRuleArea(): continue
    for li, L in enumerate(LAYERS):
        if z.IsOnLayer(L): eng.poly(shape(z.GetFilledPolysList(L)), z.GetNetCode(), li, .16)
net = '+5V_USBC_BANK2'; nc = c.classes[net]; code = b.FindNet(net).GetNetCode()
region = Polygon(RL.BANK2_BRIDGE).buffer(-.45)
have = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == net and region.buffer(.45).covers(Point(mm(t.GetPosition().x), mm(t.GetPosition().y)))]
added = []; x0, y0, x1, y1 = region.bounds; y = y0
while y <= y1 and len(have) + len(added) < RL.BANK2_BRIDGE_VIAS:
    x = x0
    while x <= x1 and len(have) + len(added) < RL.BANK2_BRIDGE_VIAS:
        px, py = RL.snap(x), RL.snap(y)
        if region.covers(Point(px, py)) and eng.lib.router_clear_via(eng.ptr, code, nc['via'], nc['clearance'], nc['drill'], px, py):
            RL.new_via(b, eng, net, nc, px, py, added)
        x += .75
    y += .75
print(f'bank 2 bridge vias: {len(have)} from routing + {len(added)} added = {len(have) + len(added)}', flush=True)
print('merged zone groups', RL.merge_zones(b, c), flush=True)
data, removed = R.finish_copper(c, b)
print(f"open {len(data.get('unconnected_items', []))}; errors", {v['type'] for v in data['violations'] if v['severity'] == 'error'}, flush=True)

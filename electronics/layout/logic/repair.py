#!/usr/bin/env python3
"""Close the open connections KiCad DRC reports on the routed logic board, one by one, with a larger search.

usage (from electronics/tools, after route_logic.py): .venv/bin/python ../layout/logic/repair.py [--rounds 2]
Reads out/logic/routing-drc.json, routes each missing connection between the two reported items
(signal layers plus the net's own plane layers, then the bottom layer; supply nets may use narrower copper, kept as copper areas),
then refills, reruns DRC with parity and rewrites routing-drc.json and repair.json.
"""
import sys, json, math, time, argparse, collections
sys.path.insert(0, '/home/sunil/git/oddstride/electronics/tools'); sys.path.insert(0, '/home/sunil/git/oddstride/electronics/layout/logic')
import route as R, route_logic as RL
from common import *
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union

F, IN2, IN3, B = 0, 2, 3, 5
ap = argparse.ArgumentParser(); ap.add_argument('--rounds', type=int, default=2); a = ap.parse_args()
c = Contract(RL.E/'logic'); log = []
for rnd in range(a.rounds):
    b = pcb.LoadBoard(str(c.pcb)); fill(b)
    drc = json.loads((c.out/'routing-drc.json').read_text()); todo = drc.get('unconnected_items', [])
    if not todo: break
    eng = R.Engine(c, b)
    for l, poly in RL.TRACK_KEEPOUT: eng.poly(Polygon(poly), -1, l, 0, kind=4)
    for l, poly in [(F, p) for n, p, *_ in RL.HAND if n.startswith('BUCK5')]: eng.poly(Polygon(poly), -1, F, .16)
    for z in b.Zones():   # filled copper of other nets is an obstacle, own fill is a target
        if z.GetIsRuleArea(): continue
        for li, L in enumerate(LAYERS):
            if z.IsOnLayer(L): eng.poly(shape(z.GetFilledPolysList(L)), z.GetNetCode(), li, .16)
    items = {}
    for f in b.GetFootprints():
        for p in f.Pads(): items[p.m_Uuid.AsString()] = p
    for t in b.GetTracks(): items[t.m_Uuid.AsString()] = t
    for z in b.Zones(): items[z.m_Uuid.AsString()] = z
    mask_all = (1 << F) | (1 << IN2) | (1 << IN3) | (1 << B)
    def cells(o, mask):
        if isinstance(o, pcb.PAD): return eng.seeds(o, mask)
        if isinstance(o, pcb.ZONE):
            out = set()
            for li, L in enumerate(LAYERS):
                if not o.IsOnLayer(L) or not mask & (1 << li): continue
                g = shape(o.GetFilledPolysList(L)).buffer(-.35)
                if g.is_empty: continue
                x0, y0, x1, y1 = g.bounds; y = y0
                while y <= y1:
                    x = x0
                    while x <= x1:
                        if g.covers(Point(x, y)): out.add((round(x/R.GRID), round(y/R.GRID), li))
                        x += .5
                    y += .5
            return out
        if o.Type() == pcb.PCB_VIA_T:
            p = o.GetPosition(); return {(round(mm(p.x)/R.GRID), round(mm(p.y)/R.GRID), li) for li in range(6) if mask & (1 << li)}
        li = LAYERS.index(o.GetLayer()); out = set()
        for e in (o.GetStart(), o.GetEnd()): out.add((round(mm(e.x)/R.GRID), round(mm(e.y)/R.GRID), li))
        return out
    added = []; fixed = 0
    for u in todo:
        objs = [items.get(i['uuid']) for i in u['items']]
        if any(o is None for o in objs): continue
        net = objs[0].GetNetname(); nc = c.classes[net]; code = objs[0].GetNetCode()
        widths = [nc['width']] + ([w for w in (.4, .2) if w < nc['width']] if nc['method'] in ('pour', 'plane') else [])
        done = False
        own = 0   # a supply net may end on its own plane or pour layers (a via into the plane), never on another net's plane
        for z in b.Zones():
            if not z.GetIsRuleArea() and z.GetNetname() == net:
                for li, L in enumerate(LAYERS):
                    if z.IsOnLayer(L): own |= 1 << li
        sig = (1 << F) | (1 << IN2) | (1 << IN3)
        for mask in (sig | own, sig | own | (1 << B)):
            for w in widths:
                snc = {**nc, 'width': w}
                src, dst = cells(objs[0], mask), cells(objs[1], mask)
                path, reason = RL.search(eng, code, snc, src, dst, mask, deadline=time.monotonic()+12, limit=8_000_000, paddings=(3, 10, 40, 150))
                if path:
                    R.lay(b, eng, net, snc, path, added); done = True; break
            if done: break
        fixed += done
        log.append(dict(round=rnd, net=net, items=[i['description'] for i in u['items']], routed=done, reason=None if done else reason))
    # narrow supply copper becomes copper areas, as in route_logic.py
    necks = {}
    for t in list(added):
        if t.Type() == pcb.PCB_VIA_T: continue
        nc = c.classes[t.GetNetname()]
        if nc['method'] in ('pour', 'plane') and mm(t.GetWidth()) < nc['width'] - 1e-6:
            A = (mm(t.GetStart().x), mm(t.GetStart().y)); D = (mm(t.GetEnd().x), mm(t.GetEnd().y))
            necks.setdefault((t.GetNetname(), LAYERS.index(t.GetLayer())), []).append((LineString([A, D]) if math.dist(A, D) > 1e-6 else Point(A)).buffer(mm(t.GetWidth())/2, 16))
            b.RemoveNative(t)
    for (n, l), g in necks.items(): RL.add_zone(b, c, n, l, unary_union(g), 50, minw=.16)
    RL.merge_zones(b, c)
    data, removed = R.finish_copper(c, b)
    print(f'round {rnd}: {len(todo)} open, {fixed} routed; now {len(data.get("unconnected_items", []))} open, '
          f'{collections.Counter(v["type"] for v in data["violations"] if v["severity"] == "error")}', flush=True)
    if not fixed: break
json.dump(log, open(c.out/'repair.json', 'w'), indent=1)

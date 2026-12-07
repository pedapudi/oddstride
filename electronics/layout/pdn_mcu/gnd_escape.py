#!/usr/bin/env python3
"""Ground first for boxed-in ground pads of the routed pdn_mcu board.

A decoupling capacitor or IC ground pad left on an F.Cu pour island has no return path. Its via matters more than where
a signal lane runs, so for each such pad (found from the board's own PWR_GND connectivity: pads, tracks, vias, fills)
this picks the via site within 2.4 mm that needs the fewest new signal tracks and vias moved, where no pad, pour-net
copper or copper inherited from the analog core is in the way; removes those few, adds the via and a 0.3 mm F.Cu stub,
and routes the removed links again with route.py --open-from. If that leaves more links open than before, the board is
restored.
usage (from electronics/tools): .venv/bin/python ../layout/pdn_mcu/gnd_escape.py
"""
import json, math, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, pad_shape, shape, fill, LAYERS
from fixups import add_via, add_track
from ripretry import key, drc, route, W
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree

mm = pcb.ToMM
NET = 'PWR_GND'


def islands(b):
    """Ground pads not joined to the main PWR_GND copper."""
    its = []
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() == NET:
                for l in LAYERS:
                    if p.IsOnLayer(l): its.append((l, pad_shape(p, l), ('pad', f.GetReference(), p.GetNumber()), p))
    for t in b.GetTracks():
        if t.GetNetname() != NET: continue
        if t.Type() == pcb.PCB_VIA_T:
            g = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
            for l in LAYERS: its.append((l, g, ('via', t.m_Uuid.AsString()), None))
        else: its.append((t.GetLayer(), LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2), ('trk', t.m_Uuid.AsString()), None))
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != NET: continue
        for l in LAYERS:
            if z.IsOnLayer(l):
                g = shape(z.GetFilledPolysList(l))
                for k, p in enumerate(getattr(g, 'geoms', [g])):
                    if not p.is_empty: its.append((l, p, ('zone', l, k), None))
    par = list(range(len(its)))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    same = {}
    for i, it in enumerate(its):
        if it[2][0] in ('pad', 'via'): same.setdefault(it[2], []).append(i)
    for v in same.values():
        for i in v[1:]: par[root(i)] = root(v[0])
    for l in LAYERS:
        idx = [i for i, it in enumerate(its) if it[0] == l]
        tree = STRtree([its[i][1] for i in idx])
        for i in idx:
            for q in tree.query(its[i][1]):
                j = idx[q]
                if j != i and its[i][1].distance(its[j][1]) < .001: par[root(i)] = root(j)
    grp = {}
    for i in range(len(its)): grp.setdefault(root(i), []).append(i)
    main = max(grp.values(), key=len)
    return [its[i][3] for g in grp.values() if g is not main for i in g if its[i][2][0] == 'pad' and its[i][0] == pcb.F_Cu]


def main():
    c = Contract(E / 'pdn_mcu'); nc = c.classes[NET]
    analog = {key(t) for t in pcb.LoadBoard(str(E / 'tools/out/pdn/pdn.kicad_pcb')).GetTracks()}
    keep = {n for n, v in c.classes.items() if v['method'] in ('pour', 'plane')}
    rep = drc(c, W / 'gnd-escape-drc.json'); before = len(rep['unconnected_items']) + sum(v['severity'] == 'error' for v in rep['violations'])
    shutil.copyfile(c.pcb, W / 'gnd-escape-before.kicad_pcb')
    b = pcb.LoadBoard(str(c.pcb)); log = []
    rules = [shape(z.Outline()) for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    for p in islands(b):
        ref = p.GetParentFootprint().GetReference(); px, py = mm(p.GetPosition().x), mm(p.GetPosition().y)
        pads = [(q.GetNetname(), l, pad_shape(q, l)) for f in b.GetFootprints() for q in f.Pads() for l in LAYERS
                if q.IsOnLayer(l) and abs(mm(q.GetPosition().x) - px) < 5 and abs(mm(q.GetPosition().y) - py) < 5]
        tr = []
        for t in b.GetTracks():
            if abs(mm(t.GetPosition().x) - px) > 8 or abs(mm(t.GetPosition().y) - py) > 8: continue   # tracks shorter than 8 mm near
            if t.Type() == pcb.PCB_VIA_T: g = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2); ls = LAYERS
            else: g = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2); ls = [t.GetLayer()]
            tr.append((t, g, ls))
        long = [t for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T and LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).distance(Point(px, py)) < 4]
        tr += [(t, LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2), [t.GetLayer()]) for t in long if all(t is not q for q, _, _ in tr)]
        best = None
        for rr in (.9, 1.2, 1.5, 1.9, 2.4):
            for k in range(48):
                a = 2 * math.pi * k / 48; x, y = px + rr * math.cos(a), py + rr * math.sin(a)
                v = Point(x, y).buffer(nc['via'] / 2); stub = LineString([(px, py), (x, y)]).buffer(.15)
                if any(r.intersects(v) for r in rules): continue
                if any(n != NET and g.distance(v) < .2 for n, l, g in pads) or any(n != NET and l == pcb.F_Cu and g.distance(stub) < .2 for n, l, g in pads): continue
                hit = [t for t, g, ls in tr if t.GetNetname() != NET and (g.distance(v) < .2 or (pcb.F_Cu in ls and g.distance(stub) < .2))]
                if any(t.GetNetname() in keep or key(t) in analog for t in hit): continue
                cost = (len(hit), rr)
                if best is None or cost < best[0]: best = (cost, x, y, hit)
        if best is None: log.append([ref, p.GetNumber(), 'no site']); continue
        (_, _), x, y, hit = best
        for t in hit: b.RemoveNative(t)
        add_via(b, NET, x, y, nc); add_track(b, NET, (px, py), (x, y), pcb.F_Cu, .3)
        log.append([ref, p.GetNumber(), round(x, 2), round(y, 2), 'moved', sorted({t.GetNetname() for t in hit})])
    fill(b); pcb.SaveBoard(str(c.pcb), b)
    route(drc(c, W / 'gnd-escape-drc.json'), 900)
    rep = drc(c, W / 'gnd-escape-drc.json'); after = len(rep['unconnected_items']) + sum(v['severity'] == 'error' for v in rep['violations'])
    if after >= before: shutil.copyfile(W / 'gnd-escape-before.kicad_pcb', c.pcb)
    print(json.dumps(dict(escapes=log, before=before, after=after, kept=after < before), indent=1))


if __name__ == '__main__':
    main()

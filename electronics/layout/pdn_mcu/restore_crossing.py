#!/usr/bin/env python3
"""Put back an analog-core crossing of a main-path pour on the routed pdn_mcu board.

The analog core crosses the battery pours with some signals on layers that carry no pour there (FAULT_N runs down the
west edge on B.Cu because F.Cu and In2 hold VBAT_RAW). When the finisher found that lane taken, it ran the same link
on a pour layer and cut the pour across the current (measure.py: VBAT_RAW F.Cu and In2 width 0). This copies the
analog tracks and vias of NET inside BOX, removes new (non-analog) copper of other signal nets in their way, removes
the net's own new copper inside BOX on the layers where the analog had none, and leaves the removed links to
route.py --open-from.
usage (from electronics/tools): .venv/bin/python ../layout/pdn_mcu/restore_crossing.py NET[:ANALOG_NET] X0 Y0 X1 Y1
(ANALOG_NET when the analog core calls the net something else, e.g. I2C3_SDA:PDN_PRI_I2C_SDA)
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, pad_shape, fill, LAYERS
from fixups import add_via, add_track
from ripretry import key
from shapely.geometry import LineString, Point, box

mm = pcb.ToMM


def geom(t):
    if t.Type() == pcb.PCB_VIA_T: return Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2), LAYERS
    return LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2), [t.GetLayer()]


def main():
    net, _, old = sys.argv[1].partition(':'); old = old or net; bx = box(*map(float, sys.argv[2:6]))
    c = Contract(E / 'pdn_mcu'); b = pcb.LoadBoard(str(c.pcb)); A = pcb.LoadBoard(str(E / 'tools/out/pdn/pdn.kicad_pcb'))
    analog = {key(t) for t in A.GetTracks()}
    keep = {n for n, v in c.classes.items() if v['method'] in ('pour', 'plane')}
    want = [t for t in A.GetTracks() if t.GetNetname() == old and geom(t)[0].intersects(bx)]
    log = dict(removed=[], added=0)
    for t in list(b.GetTracks()):
        g, ls = geom(t)
        if key(t) in analog: continue
        if t.GetNetname() == net and g.intersects(bx):
            b.RemoveNative(t); log['removed'].append(net); continue
        if t.GetNetname() in keep or t.GetNetname() == net: continue
        if any(set(ls) & set(geom(w)[1]) and g.distance(geom(w)[0]) < .2 for w in want):
            b.RemoveNative(t); log['removed'].append(t.GetNetname())
    for f in b.GetFootprints():   # a pad in the way stops it
        for p in f.Pads():
            if p.GetNetname() != net and any(p.IsOnLayer(l) and pad_shape(p, l).distance(geom(w)[0]) < .2 for w in want for l in geom(w)[1]):
                raise SystemExit(f'pad {f.GetReference()}.{p.GetNumber()} blocks the crossing')
    have = {key(t) for t in b.GetTracks()}
    for w in want:
        if key(w) in have: continue
        if w.Type() == pcb.PCB_VIA_T: add_via(b, net, mm(w.GetPosition().x), mm(w.GetPosition().y), dict(via=mm(w.GetWidth(pcb.F_Cu)), drill=mm(w.GetDrillValue())))
        else: add_track(b, net, (mm(w.GetStart().x), mm(w.GetStart().y)), (mm(w.GetEnd().x), mm(w.GetEnd().y)), w.GetLayer(), mm(w.GetWidth()))
        log['added'] += 1
    fill(b); pcb.SaveBoard(str(c.pcb), b)
    print(json.dumps(log))


if __name__ == '__main__':
    main()

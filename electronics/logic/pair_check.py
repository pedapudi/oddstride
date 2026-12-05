#!/usr/bin/env python3
"""Check that ground copper lies under every fast USB pair on a routed board.

usage: pair_check.py BOARD.kicad_pcb [--cut MM]

The pair tracks are on the top layer. The layer below (In1) must be filled LOGIC_GND under every
track, out to 0.2 mm beyond each edge. --cut removes ground in a MM-wide strip across the middle
of each pair, to prove the check fails on a gap.
"""
import argparse, sys
import pcbnew as pcb
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
PAIRS = {'HUB1_UP': ('HUB1_UP_DP', 'HUB1_UP_DM'), 'HUB_CASCADE2': ('HUB_CASCADE2_DP', 'HUB_CASCADE2_DM'), 'USB_EXP1': ('USB_EXP1_DP', 'USB_EXP1_DM'), 'USB_EXP2': ('USB_EXP2_DP', 'USB_EXP2_DM')}
mm = lambda v: v/1e6
def polys(sp):
    out = []
    for i in range(sp.OutlineCount()):
        o = sp.Outline(i); h = [[(mm(sp.Hole(i, k).CPoint(j).x), mm(sp.Hole(i, k).CPoint(j).y)) for j in range(sp.Hole(i, k).PointCount())] for k in range(sp.HoleCount(i))]
        p = Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())], h); out.append(p if p.is_valid else p.buffer(0))
    return unary_union(out) if out else Polygon()
a = argparse.ArgumentParser(); a.add_argument('pcb'); a.add_argument('--cut', type=float, default=0); a = a.parse_args()
b = pcb.LoadBoard(a.pcb); gnd = unary_union([polys(z.GetFilledPolysList(pcb.In1_Cu)) for z in b.Zones() if z.GetNetname() == 'LOGIC_GND' and z.IsOnLayer(pcb.In1_Cu) and not z.GetIsRuleArea()])
bad = 0
for name, nets in PAIRS.items():
    tr = [t for t in b.GetTracks() if t.GetNetname() in nets and t.Type() != pcb.PCB_VIA_T]
    lines = [LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x)+1e-6, mm(t.GetEnd().y))]) for t in tr]
    if a.cut and lines:
        u = unary_union(lines); c = u.interpolate(.5, normalized=True) if u.geom_type == 'LineString' else max(lines, key=lambda q: q.length).interpolate(.5, normalized=True)
        gnd_ = gnd.difference(c.buffer(a.cut/2, cap_style=3))
    else: gnd_ = gnd
    vias = [t for t in b.GetTracks() if t.GetNetname() in nets and t.Type() == pcb.PCB_VIA_T]
    miss = unary_union([l.buffer(mm(t.GetWidth())/2+.2) for l, t in zip(lines, tr)]).difference(gnd_)
    layers = sorted({b.GetLayerName(t.GetLayer()) for t in tr}); area = round(miss.area, 3)
    ok = bool(lines) and layers == ['F.Cu'] and not vias and area < .02; bad += not ok
    print('ok  ' if ok else 'FAIL', name, f'layers {layers}, vias {len(vias)}, copper length {sum(l.length for l in lines):.1f} mm, missing ground {area} mm2', '' if ok else [tuple(round(v, 1) for v in g.bounds) for g in getattr(miss, 'geoms', [miss])][:4])
print('PAIRS FAILED', bad); sys.exit(bool(bad))

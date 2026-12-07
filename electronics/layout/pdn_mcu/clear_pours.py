#!/usr/bin/env python3
"""Take new signal tracks out of the main-path pours of pdn_mcu, so the router (with layout.json fence_pours_tracks)
puts them elsewhere.

measure.py found two paths that lost copper against the analog board once new links crossed their pours:
VBAT_RAW (P_BAT_PLUS to the ideal-diode sources, 60 A) and VBAT_PROT (the shunt to the 20 A AUX fuse, 30 A).
Every track of another net that crosses the fill of a fenced pour on its layer (eroded by fence_erode_mm, as the router
fences it) and is not copper the analog board already had there (same layer and ends, whatever its net is now called)
is removed; the fills are the analog board's, since a cutting track has already cut its own gap in the present fill.
Vias stay: a via punches a hole, a track cuts the pour. Analog copper
stays: the analog layout already measured adequate with it.
usage (from electronics/tools): .venv/bin/python ../layout/pdn_mcu/clear_pours.py
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools')]
from common import Contract, pcb, shape, fill, LAYERS
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

mm = pcb.ToMM
def key(t):
    n = None   # nets were renamed (WIN is PERMIT, +5V_PRI is +5V_SW, ...); geometry identifies analog copper
    if t.Type() == pcb.PCB_VIA_T: return (n, 'via', round(mm(t.GetPosition().x), 2), round(mm(t.GetPosition().y), 2))
    e = sorted([(round(mm(t.GetStart().x), 2), round(mm(t.GetStart().y), 2)), (round(mm(t.GetEnd().x), 2), round(mm(t.GetEnd().y), 2))])
    return (n, t.GetLayer(), *e)


def main():
    c = Contract(E / 'pdn_mcu'); b = pcb.LoadBoard(str(c.pcb))
    fenced = c.config.get('fence_pours_tracks', []); erode = c.config.get('fence_erode_mm', .5)
    A = pcb.LoadBoard(str(E / 'tools/out/pdn/pdn.kicad_pcb'))
    analog = {key(t) for t in A.GetTracks()}
    # the analog board's fills: the pours as laid out, before new tracks cut gaps of their own into them
    fills = {l: unary_union([shape(z.GetFilledPolysList(l)).buffer(-erode) for z in A.Zones()
                             if not z.GetIsRuleArea() and z.GetNetname() in fenced and z.IsOnLayer(l)]) for l in LAYERS}
    log = {}
    for t in list(b.GetTracks()):
        if t.GetNetname() in fenced or key(t) in analog: continue
        if t.Type() == pcb.PCB_VIA_T: continue
        g = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)
        if g.intersects(fills[t.GetLayer()]):
            log[t.GetNetname()] = log.get(t.GetNetname(), 0) + 1; b.RemoveNative(t)
    fill(b); pcb.SaveBoard(str(c.pcb), b)
    print(json.dumps(log))


if __name__ == '__main__':
    main()
